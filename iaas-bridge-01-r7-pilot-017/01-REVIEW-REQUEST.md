# 01 — IAAS 실제 실행 브릿지 R7 (`IAAS-REAL-EXECUTION-BRIDGE-01-R7`) 독립 기술 검토 요청서 (`IAAS-BRIDGE-01-R7-PILOT-017`)

- 케이스 ID: `IAAS-BRIDGE-01-R7-PILOT-017` · 파일럿 ID: `IAAS-BRIDGE-01-R7-PILOT-017` · 작업 단위: `IAAS-REAL-EXECUTION-BRIDGE-01-R7` — Astra Handover v14.6 (`FAIL — TARGETED R7 CORRECTION REQUIRED`, `REB7-N01` High · `REB7-N02` High · `REB7-N03` Medium · `REB7-OBS-01` Low 비차단 · `REB7-OBS-02` Low 비차단) 대응 `R7-A~R7-D` 제한 교정 + 합성 통합 검증(R7) **35파일** 독립 검토 의견 요청
- 검토 단위: `IAAS-REAL-EXECUTION-BRIDGE-01-R7` (상시 연동 승인 `IAAS-EARLY-INTEROP-L1-PILOT-001` 범위 내) · 최종 승인자: `HK`(단독) · **`approval_issued: false`** · **`REAL_EXECUTION_LAYER_READY=False`** · **`PRE_A=NOT_RUN`** · **`EXECUTION=BLOCKED`** · **`d03_isolated: true`** · **`d03_mixed: false`** · **`iaas_only: true`** · **`execution_count: 0`** · **`real_regression_663_executed: 0`** · **실제 제품 663건 `NOT_RUN`**
- 회신 대상(`in_reply_to`): `IAAS-REAL-EXECUTION-BRIDGE-01` (Astra **Handover v14.6**, `IAAS-BRIDGE-01-R6-PILOT-016` Round 7 판정 **`FAIL — TARGETED R7 CORRECTION REQUIRED`** — 선행 5건 중 `3 CLOSED`(`REB6-N03`·`REB6-N04`·`REB6-OBS-01`)·`2 PARTIAL`(`REB6-N01`·`REB6-N02`), 신규 High 2건 `REB7-N01`·`REB7-N02` · Medium 1건 `REB7-N03` · 비차단 관찰 2건 `REB7-OBS-01`·`REB7-OBS-02` · 신규 Critical 0건; 회신 원문 `/workspace/iaas-interop/inbox/IAAS-BRIDGE-01-R6-PILOT-016-R7/reply-raw.txt`, 111,177B, 2,336행, SHA-256 `42685ce9ae2aa2c10089c85e3c121f45db5ab8d840339c69d7bf799aaf209997`)
- **이 요청은 실제 실행 브릿지(`BRIDGE-01`) 스레드의 R7 재검토(round 8)입니다.** READINESS-01 스레드(Round 5 `PASS`로 종결)나 실행 제어 계층 EL-R1 스레드(`CB-FINAL Pilot-005 = PASS`로 종결)의 연장 라운드가 아니며, `D-03` 감사와도 무관합니다.
- 승인 참조: HK `#179682`(선택 카드 응답 — "① `IAAS-REAL-EXECUTION-BRIDGE-01-R7` 제한 교정 착수 (`REB7-N01~03` + `OBS-01~02`, 기존 800엔트리 보호, 완료 시 `Pilot-017` 자동 게시)") · HK `#179503` · HK `#179330` · HK `#179326` · HK `#179141` · HK `#179137` · HK `#178946` · HK `#178936` · HK `#178608` · HK `#178255` · HK `#178502` · HK `#176057`(감사자료 전용 `rhk103/DART-` 완료 시 자동 게시 지시)
- 생성: 2026-12-30T12:30:19Z · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 중계: `HK`
- `message_id`: `MSG-df12916b1d742dba2aa828eeeb77c92d` (`00-CASE-MANIFEST.json`의 `message_id`와 동일)
- 이 폴더의 `bridge-01-r7/` **35파일**은 R7 산출물 **원본 바이트 그대로**입니다(`bridge-01-r7/SHA256SUMS.txt` **34/34 OK**, 자기 제외·비순환; 상위 `SHA256SUMS.txt` **37/37 OK** = 제어 2파일 + `bridge-01-r7/` 35파일, 자기 제외·비순환). 승인 발급은 하지 않으며, **검토 의견만** 회신해 주세요.
- 이 게시물은 **IAAS 전용**입니다(`D-03` 감사 폴더·산출물과 무관·미혼합, `d03_isolated: true`, `d03_mixed: false`).
- 이 폴더를 추가하는 커밋의 부모는 `56fa63ac5e896029a47a148bc5fc1687ee2fe372`(현재 `main` HEAD = 직전 `D-03 P2-R10` 게시 커밋, 무수정 — 이 커밋은 `D-03` 전용이며 IAAS 산출물을 포함하지 않습니다)입니다. 직전 IAAS 게시물은 `iaas-bridge-01-r6-pilot-016/`(커밋 `1ab1a83d3ce99cc60be1da25980cbe36a8fd94a1`, 같은 `BRIDGE-01` 스레드 R6)이며 이번 커밋은 새 폴더 `iaas-bridge-01-r7-pilot-017/`만 추가하고 이전 `iaas-*`·`d03-*` 폴더들은 수정·삭제하지 않습니다.
- **링크는 커밋 고정 `raw` URL만 사용합니다**(일반 `github.com` 폴더 화면(`tree`) 링크는 쓰지 않습니다).

## 0. 목적과 회신 요청 (요약)

1. Astra Handover v14.6(`IAAS-BRIDGE-01-R6-PILOT-016` Round 7 판정 **`FAIL — TARGETED R7 CORRECTION REQUIRED`**)의 차단 지적 **`REB7-N01`**(High) · **`REB7-N02`**(High) · **`REB7-N03`**(Medium)과 비차단 관찰 **`REB7-OBS-01`**(Low) · **`REB7-OBS-02`**(Low) 전부에 대응해 `IAAS-REAL-EXECUTION-BRIDGE-01-R7`를 제한 번들 교정(`R7-A~R7-D`)으로 완료했습니다. `REB7-N01`(활성 작업 단위를 가드 내부 독립 신뢰 기준으로 고정), `REB7-N02`(불확실 삭제 포기·보존·보고 fail-safe — Astra 권고 **대안 A** 채택: 자동 삭제 자체를 포기하고 원본 보존을 우선), `REB7-N03`(사후 확정 평가의 의미적 일치 강제), `REB7-OBS-01`(최종 보존 대조를 모든 후속 산출물 생성 이후 마지막 단계로), `REB7-OBS-02`(`OUT-09` 시험 등록 설명·로그 명칭 최신화)가 결함 원인을 실제로 제거했는지 원문 코드·JSON·문서 기준으로 독립 재검토해 주세요. 각 지적은 `CLOSED` / `PARTIAL` / `OPEN` / `NOT_VERIFIED` 중 하나로 판정해 주세요.
2. 특히 아래 **10가지 핵심 검토 항목**(`focus_reviews`)을 중점 확인해 주세요: ① **활성 작업 단위 앵커 고정**(R7-A · `REB7-N01` — `bridge_output_guard.py` `WorkUnitAnchor`(L170) + 모듈 import 시 가드 내부에서 단 한 번 생성되는 `_ACTIVE_WORK_UNIT_ANCHOR = WorkUnitAnchor(WORK_UNIT_ID, "R7", …)`(L199)와 무작위 `activation_token`; `evaluate_work_unit_claim()`(L226)에서 호출자의 `work_unit_id` 인자·`work_unit_anchor` 객체는 **CLAIM ONLY** — 불일치 거절, 일치해도 권한 없음; 비활성 작업 단위 ID 주장 → `WORK_UNIT_CLAIM_NOT_ACTIVE`(생성)/`WRITE_REPLACE_OWNERSHIP_OTHER_WORK_UNIT`(교체), **같은 활성 ID 문자열을 반복하는 비활성 앵커 객체** → `WORK_UNIT_CLAIM_INACTIVE_ANCHOR`/`WRITE_REPLACE_OWNERSHIP_INACTIVE_ANCHOR`; 소유권 레지스트리 기록을 `(path, dev, ino, work_unit_id, activation_token, anchor_active=True)`에 결속(`_create_guarded` L784, `guarded_replace_text` L888); `WORK_UNIT_ANCHOR_POLICY`(L204) 유효 범위·폐기 조건(프로세스-로컬, 모듈 reload·새 프로세스·새 활성화 시 전 기록 무효, 앵커 간 이전 불가); 이전/비활성 기록 시험은 시험 전용 fixture 경계(`_fixture_inactive_work_unit_anchor()` L248 · `_fixture_register_inactive_anchor_ownership_record()` L271, R7 tmp 밖은 `TEST_FIXTURE_OUTSIDE_R7_TMP_ROOT` 거절, 생산 경로에서 호출하지 않음); 교체 개방 후 예외 시 fd `finally` 종결 + `replace_fd_closed_in_finally` 부착; `R7-OWN-01~04`), ② **불확실 삭제 포기·보존·보고 fail-safe**(R7-B · `REB7-N02` — Astra 권고 대안 A: `FILE_OBJECT_CLEANUP_POLICY`(L118) `prefer_preserve_and_report_over_unproven_automatic_deletion: True`, `automatic_deletion_of_failed_artifact: "ABANDONED_NEVER_PERFORMED (name-based unlink cannot be bound atomically to the verified file object)"`, `delete_mechanism: "NONE — NO_RENAME_NO_UNLINK_NO_CHMOD …"`, `quarantine_restore_performed: False`; `_cleanup_created_file()`(L641)는 rename/unlink/restore/chmod를 **하지 않고** 생성 fd를 닫은 뒤 dirfd(`O_DIRECTORY\|O_NOFOLLOW`)로 고정한 부모에서 **읽기 전용** `lstat(name, dir_fd=dirfd, follow_symlinks=False)`만 수행; 결과 `outcome=PRESERVED_UNCERTAIN`, `delete_status=DELETE_NOT_ATTEMPTED`, `delete_attempted=False`, `automatic_deletion_performed=False`, `independent_confirmation_required=True`, `preservation_observation` ∈ {`PATH_HOLDS_OUR_OPENED_OBJECT`, `PATH_HOLDS_OTHER_OBJECT`, `PATH_NOW_SYMLINK`, `PATH_NOT_REGULAR_FILE`, `PATH_MISSING_NOT_REMOVED_BY_THIS_CLEANUP`, `OBSERVATION_UNAVAILABLE`, `OPENED_IDENTITY_UNAVAILABLE`, …}, `link_count_observation`·`link_count_anomaly`(+ `|LINK_COUNT_ANOMALY_OBSERVED` 부착, 제거 성공으로 승격하지 않음); `classify_cleanup_status()`(L297) 5상태 분류기 `DELETE_NOT_ATTEMPTED / DELETE_FAILED / DELETE_RESULT_UNCONFIRMED / REMOVED_VERIFIED / PRESERVED_UNCERTAIN` — `REMOVED_VERIFIED`는 정상 링크 수(1→0)+경로 부재일 때만; 이름 기반 격리·삭제 헬퍼(`_quarantine_entry`·`_unlink_quarantined`) 제거; 정상 시험 영역 정리는 별도 정책(러너 Z-01이 합성 tmp 루트 전체 삭제); `R7-CLN-01~06`·`OUT-11~13`), ③ **사후 확정 평가의 의미적 일치 강제**(R7-C · `REB7-N03` — `bridge_ledger.evaluate_final_acceptance_state(fa_state, *, execution_state, separate_record, execution_id)`(L213) 단일 계약: ① 유효 dict ② 대상 실행 상태 `COMPLETED`(fa_state 상태 + 별도 execution_state 인자, 둘 다) ③ `record_present is True` ④ `record` 유효 구조(8개 필수 필드, sha256 64-hex, `confirmation_event_seq` int, 시각 비어있지 않음) ⑤ `reason == FINAL_ACCEPTANCE_CONFIRMED_RECORD_PRESENT` ⑥ `confirmed is True` ⑦ 필수 4검사 존재 ⑧ 모든 검사값 `is True` ⑨ `mismatch_reasons`가 **실제 list이면서 빈 배열** — 누락/비-list는 즉시 `MISMATCH_REASONS_NOT_LIST` 실패이고 **[]로 정규화하지 않으며 원값 보존** ⑩ 별도로 읽은 확정 행(`separate_record`)이 모든 레코드 필드에서 일치하고 `execution_id`가 결속 — 전부 충족일 때만 `verified=True`; `recover()`(L1220)·`verify_integrity()`가 이 평가기를 사용해 모순 반환은 수용 거절(`completion_accepted=False`, `final_acceptance_confirmed=False`, `auto_rerun_allowed=False`, `approval_reuse_allowed=False`, `final_acceptance_evaluation_failures` 전파); `bridge_pipeline.evaluate_final_acceptance_post_state()`(L77)가 계약에 위임하고 사후 재조회에서 별도 `post_dump`의 확정 행·execution 상태·execution_id를 함께 전달, `final_acceptance_mismatch_reasons` 원값 전파(+`_is_list`·`final_acceptance_evaluation_failures`); 시험 전용 fault 6종 `R7_POST_CONFIRM_FAULTS`(L164): `…RECORD_PRESENT_FALSE`, `…MISMATCH_REASONS_MALFORMED`, `…REASON_ABNORMAL`, `…STATE_NOT_COMPLETED`, `…RECORD_STRUCTURE_BAD`, `…SEPARATE_ROW_MISMATCH`; `R7-FA-01~05`), ④ **최종 보존 대조를 마지막 단계로**(R7-D · `REB7-OBS-01` — `post_validate_r7.py`의 `FINAL_800_POST_VALIDATION`이 **모든 R7 산출물**(시험 결과·preservation-comparison·pre-fix 반례·합성 trial·의존성 매니페스트·보고서·`final-validation.json`) 생성 완료 **뒤 마지막 관측 단계**로 실행; `post-validation.json`에 `observation_interval`(2026-12-30T21:14:45.567~21:14:46.431 KST, 0.864초)과 `obs01_observation_after_all_other_artifacts`(선행 R7 산출물 33건 전수 목록·mtime, `last_other_artifact=final-validation.json` mtime 21:14:39.822 KST, `observation_started_after_last_other_artifact=true`, 관측 후 생성 예정 파일은 `SHA256SUMS.txt`뿐임을 명시); `finalize_r7_validation.py`에 관측 전제 순서 검사 내장(`POST_VALIDATION_EXISTS_BEFORE_FINALIZE_VIOLATES_OBS01_ORDER`, `final-validation.json`은 `final_post_validation_step.pending_after_this_file=true`); `compare_r7_preservation.py` 단계 구분 갱신; `R7-POST-01`), ⑤ **`OUT-09` 시험 등록 설명·로그 명칭 최신화**(R7-D · `REB7-OBS-02` — `OUT-09` 등록 설명을 실제 검사 대상 `post_validate_r7.py`에 맞춰 갱신(`post_validate_r5` 잔존 제거, 추적 키 `REB7-OBS-02`), 시험 본문 static 검사 목록도 `post_validate_r7.py`·`capture_r7_…`·`compare_r7_…`·`finalize_r7_…`·`run_bridge_r7_tests.py`로 최신화, `test-log.txt` OUT-09 PASS 줄·`requirements-trace.json` 설명 모두 `post_validate_r7` 명시, `R7-POST-02`가 등록 설명·로그·실제 검사 대상 3자 일치 검증), ⑥ **기대값·설명 명시 갱신 투명 공개**(기존 221개 ID 전원 유지 — `OUT-11`~`OUT-15`·`R6-OWN-04`·`R6-CLN-01~03`의 R7 의미 변경 기대값 갱신, `OUT-09`·`OUT-01`·`TR-04`·`POST-01`·`POST-05` 설명 갱신, `TR-04`·`DEP-02`·`DEP-03` `r7_execution_dependency_set` 키, `RE05`·`RI-02`·`RI-09`·`POST-05` 총수 238; 보고서 §2), ⑦ **R5·R6 계약 유지 확인**(활성 앵커·fail-safe 정책이 R5·R6 불변식(4항목 확정 행 교차검증, 승인 연결 5사건 체인, 동률 증명, `recover/verify_integrity` 동일 판정, `auto_rerun_allowed=false`, `approval_reuse_allowed=false`, 영속 GO 검증, `exit 0/2/78` 계약, R4 N06 정오표 분리, R3 시작 시각 정오표 무수정 보존)을 훼손하지 않음), ⑧ **R7 합성 통합 파이프라인**(`synthetic-pipeline-trial.json` — `execution_id=EXEC-SYNTH-TRIAL-R7`, `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `ledger_events` 11개 마지막 `FINAL_ACCEPTANCE_CONFIRMED`(seq 11), `final_acceptance_post_read_evaluation.verified=true`·`failures=[]`·`mismatch_reasons_is_list=true`·`separate_record_consistent=true`·`record_valid=true`·`execution_state_ok=true`, `final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_content_verified=true`, `final_acceptance_transaction_committed=true`, `go_persistent_verification.ok=true`, 봉인·독립 비교 `all_match`), ⑨ **보존 800엔트리·사고 기록·경계**(800엔트리 / 37,826,400B `0/0/0`, 시험 구간 21:06:42~21:12:00 KST 318초 + 모든 R7 산출물 생성 **이후 마지막 단계** 최종 관측 `post-validation.json`(관측 21:14:45.567~21:14:46.431 KST, `observation_started_after_last_other_artifact=true`) — `FINAL_800_POST_VALIDATION` 실측, 08:49 KST R2 R1 4파일 덮어쓰기 사고 기록 보존 + **R3·R4·R5·R6·R7 신규 사고 0건**, R3 시작 시각 정오표 13:01:15→13:01:11 KST 원본 무수정, R4 N06 정오표 R5 기록 유지, `d03_isolated`, 실제 제품 663건 0회·`NOT_RUN`, `approval_issued=false`·`REAL_EXECUTION_LAYER_READY=False`·`PRE_A=NOT_RUN`·`EXECUTION=BLOCKED`), ⑩ **회귀·추적 정합성**(교정 전 반례 5/5, 전체 시험 238/238(기존 221 ID 전원 보존 + R7 신규 17: `R7-OWN-01~04`·`R7-CLN-01~06`·`R7-FA-01~05`·`R7-POST-01~02`), `trace-consistency-check.json` `all_consistent=true`, 요구 키 227개, 카운터 출처 4분류).
3. **회신 형식**: 기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라. 요약 JSON 블록에는 `finding_reassessment`(`REB7-N01`·`REB7-N02`·`REB7-N03`·`REB7-OBS-01`·`REB7-OBS-02` = 5항목), `test_verification`(238 시험 재검증 집계, `preserved_221_ids_preserved`), `pre_fix_repro_verification`(5건 재현 집계), `focus_reviews`(10개 핵심 검토 항목)를 포함해 주세요. 전체 형식은 이 문서 맨 끝 **「회신 형식 (요청)」** 절에 있습니다.
4. **GitHub 본문 접근 차단 시 병행 전달**: 이 문서나 `00-BRIDGE-01-R7-REPORT.md` 본문을 GitHub raw URL로 읽지 못하는 상황이면(`BLOCK`), HK가 게시본 38파일 전체를 담은 **단일 원문 번들**(`all38.zip`, 게시 파일과 바이트 동일)로 병행 전달할 수 있습니다. GitHub 접근이 가능하면 이 문서의 커밋 고정 raw URL을 기준으로 검토해 주세요.

이 요청은 **독립 기술 검토 의견 수집**용입니다. 승인 발급, 실제 제품 663건 실행, 운영 권한 확대, 게이트 상태 승격은 요청 범위가 아닙니다. R7 산출물은 **실제 실행 권한이 아니며**, 실제 제품 `663건`은 `NOT_RUN`(실행 0회), `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=False`, `PRE_A=NOT_RUN`, `EXECUTION=BLOCKED` 상태를 유지합니다.

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 hk가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다. `00-CASE-MANIFEST.json`의 `files[]`에도 파일별 `raw_url`과 `sha256`이 들어 있습니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-CASE-MANIFEST.json` (매니페스트) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r7-pilot-017/00-CASE-MANIFEST.json` |
| `01-REVIEW-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r7-pilot-017/01-REVIEW-REQUEST.md` |
| `SHA256SUMS.txt` (제어 2파일 + `bridge-01-r7/` 35파일 = 37줄 체크섬, 자기 제외 비순환, 37/37 OK) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r7-pilot-017/SHA256SUMS.txt` |

### 1.2 `bridge-01-r7/` — `IAAS-REAL-EXECUTION-BRIDGE-01-R7` 35파일 (원본 그대로, 2,209,501B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r7-pilot-017/bridge-01-r7/<경로>`

| 파일 | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `bridge-01-r7/00-BRIDGE-01-R7-REPORT.md` | 22,510 | `dc68c7ae580851050afa671c0de0ab0abfe7555f13abb26a72e29d89ef3fe22f` | R7 종합 보고서 (REB7-N01~N03·OBS-01~02 대응표·R7-A~R7-D·교정 전 반례 5/5·238/238·R7 합성 파이프라인·보존 800 0/0/0·FINAL_800_POST_VALIDATION 최종 관측·한계) |
| `bridge-01-r7/SHA256SUMS.txt` | 3,097 | `8aed28a8a12e4e15e671f42355a44e914b1e407315d6039198845eb3e7fb18df` | bridge-01-r7 34파일 체크섬 목록 (자기 제외, 비순환, 34/34 OK; 원본 그대로) |
| `bridge-01-r7/bridge_approval.py` | 78,122 | `d54f6ea960da6bf40049007c94d4914231ee77b714b3a17a23b7fe43598e8fa2` | R6-C 승인 검증기 (R7 변경 없음, 회귀 유지 — 동률 순번 계약·승인 연결 5사건 체인) |
| `bridge-01-r7/bridge_boundary.py` | 21,337 | `c90c02ddc217a66db72b4004257f179283c0d0b195073473fb54d5f0d79088c2` | R7-A/B 출력/임시 루트·보호 목록 갱신 (R6 산출물·R6 임시 루트 포함, 800 대상) |
| `bridge-01-r7/bridge_command_pins.py` | 14,848 | `49d415741954430effb16e767229f7bec22ca43cc6e61dc7e04938ada1cea6cf` | R2-D 단일 신뢰 앵커 (R7 변경 없음, 회귀 유지) |
| `bridge-01-r7/bridge_dependency_manifest.py` | 26,380 | `bdd162e4e135719044624ad80a275eac8fae4538c84fe396232f7eb3399738ff` | R7 의존성 매니페스트 빌더 (r7_execution_dependency_set·CB-FINAL 3집합·AST 9/관리 12·R2~R7 관계) |
| `bridge-01-r7/bridge_evidence.py` | 12,479 | `3727839aa963de5cc308e70b3073515dfbf802280193017f7d9b9ed943e08708` | 증거 조립·검증 (R7 변경 없음, 회귀 기준) |
| `bridge-01-r7/bridge_ledger.py` | 85,993 | `722de559267528512c7bd764d6847f092157b1fc601fd6baf4f346ab644b5780` | R7-C 원장 (evaluate_final_acceptance_state 단일 의미 계약 10조건·mismatch_reasons 비-list 즉시 실패·[] 정규화 금지·recover/verify_integrity 적용·모순 반환 수용 거절) |
| `bridge-01-r7/bridge_manifest_verify.py` | 15,329 | `f2ff083401a55e283c23a7b1853cd4022a74d4a0a06393913bd3ecc4035dd812` | R1-F 매니페스트 검증기 (R7 변경 없음, 회귀 유지) |
| `bridge-01-r7/bridge_output_guard.py` | 60,486 | `f4edbbd7bbd39d8e933e48cc6b7742dcab297a16122ea73c4c80ef1e90499d00` | R7-A/B 출력 루트 강제 가드 (WorkUnitAnchor·_ACTIVE_WORK_UNIT_ANCHOR·activation_token·evaluate_work_unit_claim CLAIM ONLY·WORK_UNIT_ANCHOR_POLICY·소유권 레지스트리 토큰 결속·FILE_OBJECT_CLEANUP_POLICY 대안 A fail-safe 자동 삭제 포기·보존·읽기 전용 lstat 관찰·classify_cleanup_status 5상태·R2 사고 기록·EXIT_CODE_CONTRACT) |
| `bridge-01-r7/bridge_phase_evidence.py` | 35,017 | `23a1e0b53d1c594098ba09a955d12bd5ce3af0c5b6ab06308590623b28c6f807` | R6-C 사건 순번 계약 (R7 변경 없음, 회귀 유지) |
| `bridge-01-r7/bridge_pipeline.py` | 85,398 | `77b48da696834549656ee6495d2ded7ba582749aa59bab920b19680fe17870c9` | R7-C 파이프라인 (evaluate_final_acceptance_post_state가 evaluate_final_acceptance_state 계약에 위임·별도 post_dump 확정 행·execution 상태·execution_id 전달·final_acceptance_mismatch_reasons 원값 전파·R7_POST_CONFIRM_FAULTS 6종) |
| `bridge-01-r7/bridge_precheck_guard.py` | 42,728 | `4395e87f93a2310bce768a34cb7ba91bba5fd9777904da9112b0a1776bcdf7c8` | R1-D 사전검사 완전성 (R7 변경 없음, 회귀 유지) |
| `bridge-01-r7/bridge_supervisor.py` | 50,078 | `e9625e6e6bad6f1ea2a2ceedc784e710fbb8529c8e0a8b9cbcbe55d4fbe8a39d` | R4-E Supervisor auto_rerun_allowed=false·approval_reuse_allowed=false 상시 (R7 변경 없음, 회귀 유지) |
| `bridge-01-r7/bridge_test_child.py` | 4,938 | `1131c37ab3b112a0f21f407a1ede8159ec61be3bb9cb0db7aa5021505ce9b0a7` | 합성 시험 자식 (제품 아님; R7 변경 없음, 회귀 기준) |
| `bridge-01-r7/build_execution_dependency_manifest.py` | 2,069 | `2010e9ff4cc8f580aef0726e02131d91ac849db3c26986da1bc10ec62245d971` | R7 의존성 매니페스트 빌더·자기검증 (guarded_create_text 전용 생성) |
| `bridge-01-r7/capture_r7_preservation_snapshot.py` | 13,907 | `2f3535a68a922b1f09d06914c99d9ebd06a66348c9153b26601c30c9aad7b3d7` | R7 보존 스냅샷 캡처 스크립트 (800 엔트리, guarded_create_text) |
| `bridge-01-r7/compare_r7_preservation.py` | 11,926 | `70d3952d527bed72c673a55efb55d932edff9646b6d0c611bfc4ddcd2b6c351f` | R7 보존 전후 대조 스크립트 (시험 구간 관측 21:06:42~21:12:00·단계 구분·claim_scope) |
| `bridge-01-r7/emit_synthetic_trial_artifact.py` | 9,288 | `e69416f08b30a3c28b29df7ffd2afa2ad5f82d187de3238f28b0a823d02f2d0b` | R7 합성 통합 1회 시험 산출물 생성 스크립트 |
| `bridge-01-r7/execution-input-manifest.json` | 26,573 | `af975961f0553507abbfffd8e9be63ec8b91c60f17dcccc646141b57cdea45f8` | R7 최신 실행 의존성 매니페스트 (schema reb.r7.execution-input-manifest.1, AST 9 + 명시 3 = 12파일/506,753B, CB-FINAL 3집합, r7_correction_tool_set 8파일 TOOL_NOT_EXECUTION_INPUT) |
| `bridge-01-r7/final-validation.json` | 18,764 | `43d7e345d5868e10643836ac4852c65211d5d23392e2fd6daa524649e952c294` | 최종 검증 (전 파일 UTF-8·임시 잔존 0·보존 800 동일·시험 238/238·원본 20/20·R1 27/27·R2 31/31·R3 34/34·R4 34/34·R5 36/36·R6 34/34, all_valid=true, post-validation 전제 순서 검사, pending_after_this_file=true) |
| `bridge-01-r7/finalize_r7_validation.py` | 25,500 | `958215b6cbf9b47336d287261e0d060e764b822e0cafdd1da2d3fbc8ea377557` | 최종 검증 스크립트 (guarded_create_text·OBS-01 관측 전제 순서 검사 POST_VALIDATION_EXISTS_BEFORE_FINALIZE_VIOLATES_OBS01_ORDER 내장) |
| `bridge-01-r7/post-validation.json` | 15,198 | `5f79d44752aec0d6ed78184ce7c3c5a072688e90908bba44056e3313b0506e2f` | 최종 800엔트리 별도 사후 대조 — 모든 R7 산출물 생성 후 마지막 관측 (FINAL_800_POST_VALIDATION, 관측 21:14:45.567~21:14:46.431 KST, 0/0/0, observation_started_after_last_other_artifact=true, all_identical=true) |
| `bridge-01-r7/post_validate_r7.py` | 13,973 | `1d746a7416465dd70b0add57cc4c1575bf4cb0fb77c67129399ec8fea4a1b9c7` | 최종 800 사후 대조 스크립트 (모든 R7 산출물 후 마지막 단계, guarded_create_text 전용 생성) |
| `bridge-01-r7/pre-fix-counterexamples-r7.json` | 7,954 | `60dec6d68a98cc081eb164dc0fb3bcd22664b3e179df5a1dc6836b44c58f35b3` | 교정 전 반례 재현 5/5 결과 (REB7-N01~N03·OBS-01~02, R6 35파일 34/34·aggregate 0e4c8e7f…debc4c·R5 36/36·R4 34/34·R3 34/34·R2 31/31·R1 27/27 해시 일치, r6_originals_untouched=true) |
| `bridge-01-r7/preservation-after.json` | 295,607 | `46e7cfc767a81b153dee5ab24463a7ed2e0060528d1d06a26f062e8e998ba4fe` | 보존 대상 R7 작업 후 SHA-256 스냅샷 (800 엔트리) |
| `bridge-01-r7/preservation-before.json` | 295,607 | `09aa70f359d627e9dde2b108f0e0ecbc52c987d8cb350ce06dad545be9c49759` | 보존 대상 R7 작업 전 SHA-256 스냅샷 (800 엔트리) |
| `bridge-01-r7/preservation-comparison.json` | 11,739 | `2ab1e5456a8212dbd13e7a344218a9bce23ce1d910e070f4b672204be2049f9f` | 보존 전후 대조 결과 (800엔트리 37,826,400B, 0/0/0, observation_window 318초·claim_scope·단계 구분) |
| `bridge-01-r7/reproduce_r7_prefix_counterexamples.py` | 24,397 | `45cae51dace0e1616cd5d817979c9bb413df5ee3c5bbf2ed0a05d530fb68d251` | 교정 전 반례 재현 스크립트 (R6 읽기 전용 import) |
| `bridge-01-r7/requirements-trace.json` | 49,652 | `fd0213a7e4a7f8c8ae89f2968b85b747d42b4fcea09454684389f0fbcdbbd8a1` | 요구사항↔시험 추적표 (요구 키 227개·시험 238건, REB7-N01~N03·OBS-01~02·R7-* 포함) |
| `bridge-01-r7/run_bridge_r7_tests.py` | 493,389 | `b418776f229cbc3c35fbcc170b1b935bb93b937486ac6925cf8a6d3ddbb6cd88` | 238 시험 실행기 (기존 221 + R7 17 OWN/CLN/FA/POST, --output-root 가드, 감사 훅, 카운터 출처, OUT-09 명칭 최신화) |
| `bridge-01-r7/synthetic-pipeline-trial.json` | 47,314 | `935ad9132a414e51382aecb99e4bd767d7335a0fe03929548f0452d9dbfd6965` | R7 합성 통합 파이프라인 1회 시험 요약·합성 증거·봉인 영수증·FINAL_ACCEPTANCE_CONFIRMED 기록·사후 재조회 의미 평가 상태 |
| `bridge-01-r7/test-log.txt` | 31,088 | `63027c25a18628a2d4e4dac4287e289e529b831652424e755759688855f2f4d6` | 238 시험 로그 (PASS/FAIL, 21:11:08~21:11:54 KST, OUT-09 post_validate_r7 명시) |
| `bridge-01-r7/test-results.json` | 256,125 | `7851df3b59a8b6471d0b2c829530e2cd68096be01c7a0bee5fb33e9742458ff9` | 238/238 PASS · 0 FAIL 시험 결과 JSON (카운터 전부 0, counter_provenance 4분류, synthetic_only=true) |
| `bridge-01-r7/trace-consistency-check.json` | 691 | `ecaa3a4612c16149f3b867b40ce5d092ff3280b358644b5da540897d3183981e` | 추적 정합성 검사 (계획 238=결과 238=추적 238, preserved_221_ids_present, r7_new_ids_present, all_consistent=true) |

### 1.3 먼저 읽을 순서 (권장)

1. `bridge-01-r7/00-BRIDGE-01-R7-REPORT.md` — R7 종합 보고서 (`REB7-N01~N03`·`OBS-01~02` 대응표·`R7-A~R7-D`·교정 전 반례 5/5·238/238·R7 합성 파이프라인·보존 800 0/0/0·`FINAL_800_POST_VALIDATION` 최종 관측·한계; 이 요청서 §5에 원문 그대로 수록)
2. `bridge-01-r7/pre-fix-counterexamples-r7.json` · `bridge-01-r7/synthetic-pipeline-trial.json` — 교정 전 반례 재현 5/5(R6 기준선 35파일/2,059,765B·34/34·aggregate `0e4c8e7f…debc4c` 일치, R5 37파일 36/36·R4 34/34·R3 34/34·R2 31/31·R1 27/27 해시 일치) · R7 합성 통합 파이프라인 1회 시험 요약·합성 증거·봉인 영수증·사후 재조회 의미 평가 상태
3. `bridge-01-r7/test-results.json` · `bridge-01-r7/test-log.txt` · `bridge-01-r7/requirements-trace.json` · `bridge-01-r7/trace-consistency-check.json` — 238/238 시험 결과·로그·추적표(요구 키 227개)·정합성 검사
4. `bridge-01-r7/bridge_output_guard.py` — R7-A/B 출력 루트 강제 가드(`WorkUnitAnchor`·`_ACTIVE_WORK_UNIT_ANCHOR`·`activation_token`·`evaluate_work_unit_claim()`·`WORK_UNIT_ANCHOR_POLICY`·소유권 레지스트리 `(path, dev, ino, work_unit_id, activation_token, anchor_active=True)`·`FILE_OBJECT_CLEANUP_POLICY` 대안 A fail-safe 자동 삭제 포기·보존·읽기 전용 `lstat` 관찰·`classify_cleanup_status()` 5상태·`_cleanup_created_file()` 무삭제화·`EXIT_CODE_CONTRACT`·`R2_WRITE_INCIDENT_RECORD`·`R3_START_TIME_ERRATA`·`R4_N06_COUNTEREXAMPLE_FIELD_ERRATA` 보존)
5. `bridge-01-r7/bridge_ledger.py` · `bridge-01-r7/bridge_pipeline.py` — R7-C `evaluate_final_acceptance_state()` 단일 의미 계약(10조건, `mismatch_reasons` 비-list 즉시 실패·[] 정규화 금지)·`recover()`/`verify_integrity()` 적용·`evaluate_final_acceptance_post_state()` 위임·별도 `post_dump` 확정 행·execution 상태·execution_id 전달·`R7_POST_CONFIRM_FAULTS` 6종
6. `bridge-01-r7/bridge_boundary.py` · `bridge-01-r7/bridge_dependency_manifest.py` · `bridge-01-r7/execution-input-manifest.json` — R7 경로·보호 목록(800), R7 의존성 매니페스트(schema `reb.r7.execution-input-manifest.1`, AST closure 9 + 명시 비-AST 3 = 관리 12파일 / 506,753B, CB-FINAL 3집합, `r3_dependency_relationship`의 R7 관계, `r7_correction_tool_set` 8파일 `TOOL_NOT_EXECUTION_INPUT`)
7. `bridge-01-r7/capture_r7_preservation_snapshot.py` · `bridge-01-r7/compare_r7_preservation.py` · `bridge-01-r7/post_validate_r7.py` · `bridge-01-r7/preservation-before.json` · `bridge-01-r7/preservation-after.json` · `bridge-01-r7/preservation-comparison.json` · `bridge-01-r7/post-validation.json` — 800 스냅샷·시험 구간 전후 대조(21:06:42~21:12:00 KST)·모든 R7 산출물 생성 후 마지막 단계 최종 800 `FINAL_800_POST_VALIDATION` 관측(21:14:45.567~21:14:46.431 KST)
8. `bridge-01-r7/reproduce_r7_prefix_counterexamples.py` · `bridge-01-r7/run_bridge_r7_tests.py` · `bridge-01-r7/emit_synthetic_trial_artifact.py` · `bridge-01-r7/build_execution_dependency_manifest.py` · `bridge-01-r7/finalize_r7_validation.py` · `bridge-01-r7/final-validation.json` · `bridge-01-r7/SHA256SUMS.txt` — 교정 전 반례 재현기·238 시험 실행기·산출물 빌더·최종 검증(관측 전제 순서 검사 내장)·원본 체크섬(34/34 OK)
9. `bridge-01-r7/bridge_approval.py` · `bridge-01-r7/bridge_command_pins.py` · `bridge-01-r7/bridge_evidence.py` · `bridge-01-r7/bridge_manifest_verify.py` · `bridge-01-r7/bridge_phase_evidence.py` · `bridge-01-r7/bridge_precheck_guard.py` · `bridge-01-r7/bridge_supervisor.py` · `bridge-01-r7/bridge_test_child.py` — R1/R2/R4/R6 코드 유지(8파일, 회귀 기준·무변경)

> 참고: R6 기준선 35파일은 직전 게시물 `iaas-bridge-01-r6-pilot-016/`(커밋 `1ab1a83d3ce99cc60be1da25980cbe36a8fd94a1`)의 `bridge-01-r6/`에, R5 기준선 37파일은 `iaas-bridge-01-r5-pilot-015/`(커밋 `b7bcbc0f35e047aa045d16ffeb8e8bb48d13fdfb`)의 `bridge-01-r5/`에, R4 기준선 35파일은 `iaas-bridge-01-r4-pilot-014/`(커밋 `a5ca83bafc0114a5dc1514fa08c642cdf176cada`)의 `bridge-01-r4/`에, R3 기준선 35파일은 `iaas-bridge-01-r3-pilot-013/`(커밋 `168c6ab607967c41d6028732e1d30f0ca11fcf72`)의 `bridge-01-r3/`에, R2 기준선 32파일은 `iaas-bridge-01-r2-pilot-012/`(커밋 `344143b46c63f3def206c5ed190008d0cd5a9b26`)의 `bridge-01-r2/`에, R1 기준선 28파일은 `iaas-bridge-01-r1-pilot-011/`(커밋 `16bcc23daa001e413aee335889c8159c67b05054`)의 `bridge-01-r1/`에 원본 그대로 공개되어 있습니다(raw URL 템플릿 `https://raw.githubusercontent.com/rhk103/DART-/<해당 커밋>/<폴더>/bridge-01-r{k}/<경로>`). 원본 `IAAS-REAL-EXECUTION-BRIDGE-01`(21파일)은 공개 게시되어 있지 않으며 초기 검토는 첨부 번들로 제출됐습니다. R7 폴더에는 R7 산출물 35파일만 있습니다. 이전 `iaas-*` 폴더는 무수정 보존입니다.

## 2. 재검토 체크리스트 (`IAAS-REAL-EXECUTION-BRIDGE-01-R7`)

아래 각 지적에 대해 **R7 교정이 결함 원인을 실제로 제거했는지**를 원문 코드·JSON·문서 기준으로 독립 확인해 주세요. 각 항목 판정은 `CLOSED` / `PARTIAL` / `OPEN` / `NOT_VERIFIED` 중 하나로 주세요.

### 2.1 Handover v14.6 신규 결함·관찰 5건 해소 확인 (`REB7-N01`·`REB7-N02` High · `REB7-N03` Medium · `REB7-OBS-01`·`REB7-OBS-02` Low)

| ID | 심각도 | v14.6 지적(요지) | R7 교정 위치 | 확인 포인트 (시험) |
|---|---|---|---|---|
| **REB7-N01** | High | 활성 작업 단위가 가드 내부에 독립적으로 고정되지 않고, 호출자가 전달한 `work_unit_id` 인자와 비교되어 생성·교체 권한의 근거가 된다. 가드 내부 독립 신뢰 기준(활성 작업 단위)을 고정하고 호출자 주장은 권한이 아니어야 한다 | R7-A · `bridge_output_guard.py` | `WorkUnitAnchor`(L170) — 모듈 import 시 **가드 내부에서 단 한 번** 생성되는 `_ACTIVE_WORK_UNIT_ANCHOR = WorkUnitAnchor(WORK_UNIT_ID, "R7", …)`(L199), 권한 근거는 **앵커 객체 동일성 + import마다 생성되는 무작위 `activation_token`**, `work_unit_id` 문자열은 표식일 뿐. `evaluate_work_unit_claim()`(L226) — 호출자의 `work_unit_id` 인자·`work_unit_anchor` 객체는 **CLAIM ONLY**: 비활성 작업 단위 ID 문자열 주장 → `WORK_UNIT_CLAIM_NOT_ACTIVE`(생성)/`WRITE_REPLACE_OWNERSHIP_OTHER_WORK_UNIT`(교체), **같은 활성 ID 문자열을 반복하는 비활성 앵커 객체** → `WORK_UNIT_CLAIM_INACTIVE_ANCHOR`/`WRITE_REPLACE_OWNERSHIP_INACTIVE_ANCHOR`. 소유권 레지스트리 기록을 `(path, dev, ino, work_unit_id, activation_token, anchor_active=True)`에 결속(`_create_guarded` L784, `guarded_replace_text` L888) — 문자열이 활성 ID와 같아도 활성 앵커 토큰이 아니면 refuse. `WORK_UNIT_ANCHOR_POLICY`(L204) 유효 범위·폐기 조건: 프로세스-로컬(가드 모듈 인스턴스), 앵커 토큰 결속, 모듈 reload·새 프로세스·새 활성화 시 전 기록 무효, 앵커 간 이전 불가. 이전/비활성 기록 시험은 시험 전용 fixture 경계(`_fixture_inactive_work_unit_anchor()` L248 · `_fixture_register_inactive_anchor_ownership_record()` L271 — R7 tmp 밖 경로는 `TEST_FIXTURE_OUTSIDE_R7_TMP_ROOT` 거절, 생산 경로에서 호출하지 않음). 교체 개방 후 예외 시 fd를 `finally`에서 닫고 예외에 `replace_fd_closed_in_finally` 부착. 시험 R7-OWN-01~04 · OUT-14 · R6-OWN-04 |
| **REB7-N02** | High | 격리 파일 FD 신원 검증 후 최종 삭제를 이름(qname) 기반 `unlinkat`으로 수행해 검증(fd)과 삭제(이름)가 서로 다른 식별 수단이며, 그 사이 qname이 바뀌면 다른 객체가 삭제될 수 있다(교정 전 반례에서 실제로 이름 기반 삭제가 외부 객체를 지우고도 `removed=True` 보고). 격리·복원의 이름 부재 확인↔rename 사이에도 일체성 공백이 있었다. 배타적 변경이 확인되지 않는 영역은 자동 정리보다 불완전 산출물 보존과 잔존 보고를 우선해야 한다 | R7-B · `bridge_output_guard.py` (Astra 권고 **대안 A** 채택) | `FILE_OBJECT_CLEANUP_POLICY`(L118): `prefer_preserve_and_report_over_unproven_automatic_deletion: True`, `automatic_deletion_of_failed_artifact: "ABANDONED_NEVER_PERFORMED (name-based unlink cannot be bound atomically to the verified file object)"`, `delete_mechanism: "NONE — NO_RENAME_NO_UNLINK_NO_CHMOD …"`, `quarantine_restore_performed: False` — **자동 삭제 자체를 포기**(fail-safe 보존). `_cleanup_created_file()`(L641)는 이제 아무것도 rename/unlink/restore/chmod 하지 않고: (1) 생성 fd를 닫고 (2) dirfd(`O_DIRECTORY\|O_NOFOLLOW`)로 고정한 부모에서 **읽기 전용** `lstat(name, dir_fd=dirfd, follow_symlinks=False)`으로 상태만 관찰. 결과: `outcome="PRESERVED_UNCERTAIN"`, `delete_status="DELETE_NOT_ATTEMPTED"`, `delete_attempted=False`, `automatic_deletion_performed=False`, `independent_confirmation_required=True`, `preservation_observation` ∈ {`PATH_HOLDS_OUR_OPENED_OBJECT`, `PATH_HOLDS_OTHER_OBJECT`, `PATH_NOW_SYMLINK`, `PATH_NOT_REGULAR_FILE`, `PATH_MISSING_NOT_REMOVED_BY_THIS_CLEANUP`, `OBSERVATION_UNAVAILABLE`, `OPENED_IDENTITY_UNAVAILABLE`, …}; 링크 수 이상: `link_count_observation`·`link_count_anomaly`, `preservation_observation`에 `\|LINK_COUNT_ANOMALY_OBSERVED` 부착(제거 성공으로 승격하지 않음). `classify_cleanup_status()`(L297): 권고 상태 집합 `DELETE_NOT_ATTEMPTED / DELETE_FAILED / DELETE_RESULT_UNCONFIRMED / REMOVED_VERIFIED / PRESERVED_UNCERTAIN` 분류기(삭제 호출 실패와 사후 확인 실패 구분), `REMOVED_VERIFIED`는 정상 링크 수(1→0)+경로 부재일 때만이며 링크 수 이상은 승격하지 않음. 이름 기반 격리·삭제 헬퍼(`_quarantine_entry`·`_unlink_quarantined`) 제거 — rename 자체가 없어 기존 객체 덮어쓰기·임의 복원 충돌이 성립하지 않음. 정상 시험 영역 정리는 별도 정책(러너 Z-01이 합성 tmp 루트 전체 삭제). 시험 R7-CLN-01~06 · OUT-11~13 · R6-CLN-01~03 |
| **REB7-N03** | Medium | R6 평가기는 `confirmed`·`checks`만 보고 성공을 판정했다 — `record_present=False`, 비완료 상태, 비정상 사유, 깨진 `record` 구조를 VERIFIED로 승격하고, 비-list `mismatch_reasons`를 빈 배열로 정규화했으며, `bridge_ledger.recover()`는 `confirmed is True`만으로 `completion_accepted=True`를 반환했다. 사후 확정 평가의 의미적 일치를 강제해야 한다 | R7-C · `bridge_ledger.py`, `bridge_pipeline.py` | `bridge_ledger.evaluate_final_acceptance_state(fa_state, *, execution_state, separate_record, execution_id)`(L213) 단일 의미 계약 — `verified=True`는 다음 전부 충족일 때만: ① 입력 dict ② 대상 실행 상태 `COMPLETED`(fa_state 상태 + 별도 execution_state 인자, 둘 다) ③ `record_present is True` ④ `record` 유효 구조(8개 필수 필드, sha256 64-hex, `confirmation_event_seq` int, 시각 비어있지 않음) ⑤ `reason == FINAL_ACCEPTANCE_CONFIRMED_RECORD_PRESENT` ⑥ `confirmed is True` ⑦ 필수 4검사 존재 ⑧ 모든 검사값 `is True` ⑨ `mismatch_reasons`가 **실제 list이면서 빈 배열** — 누락/비-list는 즉시 `MISMATCH_REASONS_NOT_LIST` 실패, **[]로 정규화하지 않고 원값 그대로 보존** ⑩ 별도로 읽은 확정 행(`separate_record`)이 평가 대상 `record`와 모든 레코드 필드에서 일치하고 `execution_id`가 결속. `recover()`(L1220)·`verify_integrity()`가 이 평가기를 사용 — 모순 반환은 수용 거절(`completion_accepted=False`, `final_acceptance_confirmed=False`, `auto_rerun_allowed=False`, `approval_reuse_allowed=False`, `final_acceptance_evaluation_failures` 전파). `bridge_pipeline.evaluate_final_acceptance_post_state()`(L77)가 계약에 위임하고 사후 재조회 블록에서 **별도로 읽은 `post_dump`의 `final_acceptance` 행·execution 상태·execution_id를 함께 전달**. `final_acceptance_mismatch_reasons`는 원값 전파(비-list를 []로 정규화하지 않음)하고 `final_acceptance_mismatch_reasons_is_list`·`final_acceptance_evaluation_failures` 기록. 시험 전용 fault 6종 `R7_POST_CONFIRM_FAULTS`(L164): `…RECORD_PRESENT_FALSE`, `…MISMATCH_REASONS_MALFORMED`, `…REASON_ABNORMAL`, `…STATE_NOT_COMPLETED`, `…RECORD_STRUCTURE_BAD`, `…SEPARATE_ROW_MISMATCH`. 시험 R7-FA-01~05 |
| REB7-OBS-01 | Low(비차단) | R6 최종 보존 대조(`post-validation.json` 19:13:15)가 합성 trial(19:13:16)·반례(19:13:19)·보고서(19:14:57)·final-validation(19:15:13)·SHA256SUMS(19:15:21)보다 먼저 끝났다. 최종 보존 대조를 모든 후속 산출물 생성 이후로 옮기는 것이 좋다 | R7-D · `post_validate_r7.py`, `finalize_r7_validation.py`, `compare_r7_preservation.py` | `post_validate_r7.py`(`FINAL_800_POST_VALIDATION`)가 **모든 R7 산출물**(시험 결과·preservation-comparison·pre-fix 반례·합성 trial·의존성 매니페스트·보고서·`final-validation.json`) 생성 완료 **뒤 마지막 관측 단계**로 실행. `post-validation.json`에 `observation_interval`(시작 `2026-12-30T21:14:45.567+09:00`·종료 `21:14:46.431+09:00`, 0.864초)과 `obs01_observation_after_all_other_artifacts`(선행 R7 산출물 전수 목록·mtime, `last_other_artifact=final-validation.json` mtime 21:14:39.822 KST, `latest_other_artifact_mtime_epoch ≤ observation_started_epoch` 판정, `observation_started_after_last_other_artifact=True`, 관측 후 생성 예정 파일은 `SHA256SUMS.txt`(체크섬 매니페스트, 보호 800엔트리 무접촉)뿐임을 명시). `finalize_r7_validation.py`가 **관측 전제 순서 검사** 내장: `final-validation.json` 생성 시점에 `post-validation.json`이 아직 없어야 하며(`POST_VALIDATION_EXISTS_BEFORE_FINALIZE_VIOLATES_OBS01_ORDER`), `final-validation.json`은 이 순서를 `final_post_validation_step.pending_after_this_file=true`로 남김. `compare_r7_preservation.py`의 단계 구분도 "시험 실행 구간 관측"과 "최종 사후 대조(별도 단계, REB7-OBS-01)"로 갱신. 시험 R7-POST-01 |
| REB7-OBS-02 | Low(비차단) | R6 `OUT-09`의 실제 검사 대상은 `post_validate_r6.py`인데 등록 설명과 `test-log`에 `post_validate_r5`가 남아 있다. `OUT-09` 시험 등록 설명·로그 명칭을 최신화하는 것이 좋다 | R7-D · `run_bridge_r7_tests.py`, `test-log.txt`, `requirements-trace.json` | `OUT-09` 등록 설명을 실제 검사 대상 `post_validate_r7.py`에 맞춰 갱신(`post_validate_r5` 잔존 제거, 추적 키 `REB7-OBS-02` 부여). 시험 본문의 static 검사 목록도 `post_validate_r7.py`·`capture_r7_…`·`compare_r7_…`·`finalize_r7_…`·`run_bridge_r7_tests.py`로 최신화. `test-log.txt`의 OUT-09 PASS 줄과 `requirements-trace.json`의 설명이 모두 `post_validate_r7`을 명시. `R7-POST-02` 시험이 등록 설명·로그·실제 검사 대상 3자 일치를 검증. 시험 R7-POST-02 |

### 2.2 R7-A~R7-D 트랙 대응

| 트랙 | 범위 | 구현/교정 파일 | 종료 조건 충족 근거 |
|---|---|---|---|
| R7-A | 활성 작업 단위 앵커 고정·불확실 삭제 포기 보존 (`REB7-N01`·`REB7-N02`) | `bridge_output_guard.py`, `bridge_boundary.py` | `WorkUnitAnchor`·`_ACTIVE_WORK_UNIT_ANCHOR`·`activation_token`·`evaluate_work_unit_claim()` CLAIM ONLY·`WORK_UNIT_ANCHOR_POLICY`·레지스트리 `(…, activation_token, anchor_active=True)` 결속·fixture 경계·FD `finally` 종결, `FILE_OBJECT_CLEANUP_POLICY` 대안 A(자동 삭제 없음)·`_cleanup_created_file()` 읽기 전용 관찰·`classify_cleanup_status()` 5상태, `R7-OWN-01~04`·`R7-CLN-01~06` |
| R7-B | 불확실 삭제 포기·보존·보고 fail-safe (`REB7-N02`) | `bridge_output_guard.py` | Astra 권고 대안 A 채택: `prefer_preserve_and_report_over_unproven_automatic_deletion=True`, `delete_mechanism=NONE`, `quarantine_restore_performed=False`; 삭제 미시도(`DELETE_NOT_ATTEMPTED`)·`PRESERVED_UNCERTAIN`·`independent_confirmation_required=True`; 링크 수 이상 미승격; 이름 기반 격리·삭제 헬퍼 제거 |
| R7-C | 사후 확정 평가 의미적 일치 강제 (`REB7-N03`) | `bridge_ledger.py`, `bridge_pipeline.py` | `evaluate_final_acceptance_state()` 10조건 단일 계약·`recover()`/`verify_integrity()` 적용·`evaluate_final_acceptance_post_state()` 위임·별도 확정 행·execution 상태·execution_id 결속·비-list `mismatch_reasons` 즉시 실패·원값 보존·fault 6종, `R7-FA-01~05` |
| R7-D | 최종 관측 순서·`OUT-09` 명칭 최신화 (`REB7-OBS-01`·`REB7-OBS-02`) | `post_validate_r7.py`, `finalize_r7_validation.py`, `compare_r7_preservation.py`, `run_bridge_r7_tests.py`, `test-log.txt`, `requirements-trace.json` | 모든 R7 산출물 후 마지막 `FINAL_800_POST_VALIDATION` 관측·`observation_interval`·`obs01_observation_after_all_other_artifacts`·finalize 전제 순서 검사, `OUT-09` 설명·로그·대상 3자 `post_validate_r7` 일치, `R7-POST-01~02` |

### 2.3 교정 전(pre-fix) 반례 재현 확인 (`pre-fix-counterexamples-r7.json`)

R6 기준선 `/workspace/downloads/iaas-real-execution-bridge-01-r6/`(35파일, 2,059,765B, `SHA256SUMS.txt` **34/34 일치**·sha256 `b3b577cc94d7e6b8d1ea924b8e0e5885ba689d744ef063087ed181c60a47e3d7`·aggregate `0e4c8e7f21b54f405eb7ee443465c49472fb60c38bcffb4d6a35693a35debc4c` 일치·읽기 전용 import/열람, 1바이트도 변경 없음)와 R5 기준선(`36/36 일치`), R4 기준선(`34/34 일치`), R3 기준선(`34/34 일치`), R2 기준선(`31/31 일치`), R1 기준선(`27/27 일치`)에서 **5건 전부 재현**(`counterexample_count=5`, `defect_reproduced_count=5`, `all_defects_reproduced=true`, `r6_originals_untouched=true`, `prefix_temp_root_residue=0`, `generated_at_kst=2026-12-30T21:12:54+09:00`):

| ID | 심각도 | 관측값(R6 코드·산출물) |
|---|---|---|
| **REB7-N01** | High | R6 가드가 호출자 주장 `work_unit_id="IAAS-REAL-EXECUTION-BRIDGE-01-R5"`로 생성 승인·기록, 같은 주장으로 교체 승인(내용 변경), 레지스트리에 `activation_token` 없음, 내부 활성 앵커 없음 |
| **REB7-N02** | High | 격리 fd 검증 후 이름 기반 unlink 직전 qname을 외부 객체로 바꾸면 R6가 **외부 객체를 이름으로 삭제**하고도 `removed=True`·`residual_preserved=False` 보고(`POST_UNLINK_LINK_COUNT_UNCHANGED`), 자기 객체는 이동된 이름으로 잔존 |
| **REB7-N03** | Medium | R6 평가기가 `record_present=False`·비완료 상태·비정상 사유·깨진 record 구조 모두 `verified=True`, 비-list `mismatch_reasons`를 []로 정규화해 `verified=True`; R6 `recover()`가 모순 상태에 `completion_accepted=True` 반환 |
| **REB7-OBS-01** | Low | R6 `post-validation.json` 19:13:15 종료 후 합성 trial(19:13:16)·반례(19:13:19)·보고서(19:14:57)·final-validation(19:15:13)·SHA256SUMS(19:15:21) 등 6건이 더 늦게 완료 |
| **REB7-OBS-02** | Low | R6 `OUT-09` 등록 설명·`test-log` L187에 `post_validate_r5` 잔존, 실제 검사 대상은 `post_validate_r6.py` |

교정 후 동일 입력은 `test-results.json`의 R7-OWN-01~04·R7-CLN-01~06·R7-FA-01~05·R7-POST-01~02에서 전부 차단·보존·거부·순서 보장으로 뒤집힘을 확인해 주세요.

### 2.4 합성 전용 EX-08급 통합 파이프라인 확인 (R7)

단일 흐름: **PRE-A 원문(승인 전) → 승인 원문(PRE-A digest) → 사전검사 → 합성 원장(REQUESTED→VALIDATED→AUTHORIZED→소비→dispatch) → Supervisor gate(PRE_GO_GATES_VERIFIED → SPAWN_GATE_CONFIRMED → GO → mark_running+GO_SENT → 원장 재조회 영속 검증) → 합성 자식 → 결과 캡처 → 증거 생성·디스크 재독해·재검증 → 독립 비교 → 봉인 영수증 → VERIFIED → 최종 사전검증 → COMPLETED → `confirm_final_acceptance()`(FINAL_ACCEPTANCE_CONFIRMED 행+이벤트 단일 트랜잭션) → 사후 재조회(`evaluate_final_acceptance_post_state()` R7 의미 계약 위임·`verified=true`·`failures=[]`, `POST_COMMIT_REREAD_VERIFIED`)**.

- `synthetic-pipeline-trial.json`(독립 1회 시험): `execution_id=EXEC-SYNTH-TRIAL-R7`, `approval_record_id=SYNTH-TRIAL-APPROVAL-R7`(합성, 실제 발급 아님), `mode=SYNTHETIC_TEST`, `synthetic_only=true`, `real_execution=false`, `approval_issued=false`, `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `ledger_states=[REQUESTED, VALIDATED, AUTHORIZED, DISPATCH_MARKED, RUNNING, RESULT_CAPTURED, VERIFIED, COMPLETED]`, `pre_completion_verification.confirmed=true`(11/11), `final_acceptance_confirmed=true`, `final_acceptance_confirmation_recorded=true`, `final_acceptance_transaction_committed=true`, `final_acceptance_post_commit_reread_verified=true`, `final_acceptance_content_verified=true`, `final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_post_read_evaluation.verified=true`·`failures=[]`·`mismatch_reasons_is_list=true`·`separate_record_consistent=true`·`record_valid=true`·`execution_state_ok=true`·`record_execution_id_consistent=true`, `final_acceptance_post_state.confirmed=true`(checks 4/4: `execution_row_binding`, `completion_event_sealed_receipt_recorded`, `sealed_receipt_matches_completion_event`, `confirmation_event_seq_bound`), `ledger_events` 11개(`APPROVAL_CONSUMED`…`EXECUTION_COMPLETED`, **`FINAL_ACCEPTANCE_CONFIRMED`**), `final_acceptance_record`(`confirmation_event_seq=11`, `confirmed_at_utc=2026-12-30T12:13:06.897397Z`), `supervisor_result.go_persistent_verification.ok=true`, `auto_rerun_allowed=false`, `approval_reuse_allowed=false`, 증거 `final_trust_verdict=PASS`, `generated_equals_disk_bytes=true`, `disk_evidence_revalidated=true`, 독립 비교 `all_match`; 증거 sha256 `a0e3e51b30f9aab692b08d32c0c12e1906190fa3d9706db15afa23935523922d`(11,375B), 결과 sha256 `5c1c38955abcebe06f3c8eb3f92f05840b127b0d6cf68c3760afa1967eebb976`(136B), 봉인 영수증 sha256 `058ea1f1de9c94f18317cc8a1b73f018806cd46ba06ed7087e219415c7dc74e7`, 명령 핀 sha256 `82fe13954a5a48d4c01366d667976b4ce1b1966e66c2658ebdc9391c1b462b8b`, 승인 sha256 `09a1498ce6e653394783b496cc3d785168a1da107f4eb169b8432312ff9bb471`, PRE-A 증거 sha256 `e10212801d2c376056061c8c9112c5e1b4c4287baa49e6689806ea2b6ee26fd6`.
- R7 교정 경로 확인: 비활성 작업 단위 ID·같은 활성 ID 문자열의 비활성 앵커 거절(R7-OWN-01~03) / 활성 앵커 정상 생성·교체와 FD 수명(R7-OWN-04) / 삭제 미시도 보존 보고(R7-CLN-01) / 격리·자동 삭제 없음, 경로의 외부 객체 무접촉(R7-CLN-02) / 충돌 보호(R7-CLN-03) / 삭제 호출 실패↔사후 확인 실패 구분(R7-CLN-04) / 링크 수 이상 미승격(R7-CLN-05) / 잔존 보고·FD 수명 정합성(R7-CLN-06) / 사후 확정 모순 반환 전건 거절(R7-FA-01~05) / 최종 관측 순서(R7-POST-01) / OUT-09 명칭 3자 일치(R7-POST-02).
- `run_real_execution_request()` — `REAL_EXECUTION_LAYER_READY=False` 모듈 상수로 **영구 BLOCKED**, 실제 실행 0(RI-01). 실제 dispatch 허용값 생성 0건.

### 2.5 핵심 검토 항목 10가지 (`focus_reviews`)

회신 JSON의 `focus_reviews` 객체에 아래 **10개 키**로 각각 `{verdict, summary, evidence_ref}`를 적어 주세요.

| 키 | 검토 대상 | 확인 요청 사항 |
|---|---|---|
| `active_work_unit_anchor_review` | R7-A · `REB7-N01` | `bridge_output_guard.py` `WorkUnitAnchor`(L170)·모듈 import 시 가드 내부 단일 생성 `_ACTIVE_WORK_UNIT_ANCHOR`(L199)·무작위 `activation_token`·`evaluate_work_unit_claim()`(L226) CLAIM ONLY·비활성 ID 문자열 주장 거절(`WORK_UNIT_CLAIM_NOT_ACTIVE`/`WRITE_REPLACE_OWNERSHIP_OTHER_WORK_UNIT`)·같은 활성 ID 문자열의 비활성 앵커 객체 거절(`WORK_UNIT_CLAIM_INACTIVE_ANCHOR`/`WRITE_REPLACE_OWNERSHIP_INACTIVE_ANCHOR`)·레지스트리 기록 `(path, dev, ino, work_unit_id, activation_token, anchor_active=True)` 결속·문자열 일치만으로 권한 없음·`WORK_UNIT_ANCHOR_POLICY`(프로세스-로컬·reload/새 프로세스 시 전 기록 무효)·fixture 경계(`TEST_FIXTURE_OUTSIDE_R7_TMP_ROOT`)·교체 후 예외 fd `finally` 종결·`R7-OWN-01~04`·`OUT-14`·`R6-OWN-04` |
| `cleanup_preserve_failsafe_policy_review` | R7-B · `REB7-N02` | Astra 권고 대안 A: `FILE_OBJECT_CLEANUP_POLICY`(L118) `prefer_preserve_and_report_over_unproven_automatic_deletion=True`·`automatic_deletion_of_failed_artifact=ABANDONED_NEVER_PERFORMED`·`delete_mechanism=NONE — NO_RENAME_NO_UNLINK_NO_CHMOD`·`quarantine_restore_performed=False`·`_cleanup_created_file()`(L641) 무삭제(fd 닫기 + dirfd `O_DIRECTORY\|O_NOFOLLOW` 고정 부모 읽기 전용 `lstat`만)·`outcome=PRESERVED_UNCERTAIN`·`delete_status=DELETE_NOT_ATTEMPTED`·`delete_attempted=False`·`automatic_deletion_performed=False`·`independent_confirmation_required=True`·`preservation_observation` 집합·`link_count_observation`/`link_count_anomaly` 이상 미승격·`classify_cleanup_status()`(L297) 5상태·`REMOVED_VERIFIED`는 정상 링크 수 1→0+경로 부재일 때만·이름 기반 격리·삭제 헬퍼 제거·`R7-CLN-01~06`·`OUT-11~13`·`R6-CLN-01~03` |
| `post_read_semantic_evaluation_contract_review` | R7-C · `REB7-N03` | `bridge_ledger.evaluate_final_acceptance_state()`(L213) 10조건(유효 dict·`COMPLETED` 둘 다·`record_present is True`·record 8필수 필드/64-hex/int seq/시각·정상 reason·`confirmed is True`·필수 4검사·전 검사 `is True`·`mismatch_reasons` 실제 list+빈 배열, 누락/비-list 즉시 `MISMATCH_REASONS_NOT_LIST`·[] 정규화 금지·원값 보존·별도 확정 행 모든 필드 일치+execution_id 결속)·`recover()`/`verify_integrity()` 적용·모순 반환 수용 거절·`auto_rerun_allowed=false`·`approval_reuse_allowed=false`·`evaluate_final_acceptance_post_state()` 위임·별도 `post_dump` 행·상태·execution_id 전달·`final_acceptance_mismatch_reasons_is_list`·`final_acceptance_evaluation_failures`·`R7_POST_CONFIRM_FAULTS` 6종·`R7-FA-01~05` |
| `late_final_observation_order_review` | R7-D · `REB7-OBS-01` | `post_validate_r7.py` `FINAL_800_POST_VALIDATION` 마지막 관측 단계·`post-validation.json` `observation_interval`(21:14:45.567~21:14:46.431 KST)·`obs01_observation_after_all_other_artifacts`(선행 33건 전수·`last_other_artifact=final-validation.json` 21:14:39.822 KST·`observation_started_after_last_other_artifact=true`·관측 후 `SHA256SUMS.txt`뿐)·`finalize_r7_validation.py` 관측 전제 순서 검사(`POST_VALIDATION_EXISTS_BEFORE_FINALIZE_VIOLATES_OBS01_ORDER`)·`final_post_validation_step.pending_after_this_file=true`·`compare_r7_preservation.py` 단계 구분·`R7-POST-01` |
| `out09_naming_consistency_review` | R7-D · `REB7-OBS-02` | `OUT-09` 등록 설명 `post_validate_r7` 명시(`post_validate_r5` 잔존 제거)·추적 키 `REB7-OBS-02`·static 검사 목록 최신화(`post_validate_r7.py`·`capture_r7_…`·`compare_r7_…`·`finalize_r7_…`·`run_bridge_r7_tests.py`)·`test-log.txt` OUT-09 PASS 줄과 `requirements-trace.json` 설명 `post_validate_r7` 일치·`R7-POST-02` 3자 일치 검증 |
| `expectation_revision_transparency_review` | R7 · 기대값·설명 갱신 | 기존 221개 ID 전원 유지·R7 의미 변경 기대값 갱신 공개(`OUT-11`·`OUT-12`·`OUT-13`·`OUT-14`·`OUT-15`·`R6-OWN-04`·`R6-CLN-01~03`), 설명·수치 갱신(`OUT-09`·`OUT-01`·`TR-04`·`POST-01`·`POST-05`·`RE05`·`RI-02`·`RI-09`), 의존성 키 갱신(`TR-04`·`DEP-02`·`DEP-03` `r7_execution_dependency_set`), 보고서 §2·`test-results.json`·`requirements-trace.json` 대조 |
| `prior_invariant_retention_review` | R5·R6 계약 유지 | R5 4항목 확정 행 교차검증·승인 연결 5사건 체인·동률 증명·`recover()`/`verify_integrity()` 동일 판정·`auto_rerun_allowed=false`·`approval_reuse_allowed=false`·영속 GO 검증·`exit 0/2/78` 계약·R4 N06 정오표 R5 기록 유지(R4 원본 무수정)·R3 시작 시각 정오표 13:01:15→13:01:11 KST 원본 무수정 보존·R6 계약(소유권 레지스트리·사후 재조회 내용 검증 분리·회복 사유 전파·사건 순번 계약) 유지 |
| `synthetic_pipeline_r7_review` | R7 · `RI-01~10` · `synthetic-pipeline-trial.json` | R7 의미 계약 위임 경로, `execution_id=EXEC-SYNTH-TRIAL-R7`, `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `pre_completion_verification.confirmed=true`(11/11), `final_acceptance_confirmed=true`, `final_acceptance_confirmation_recorded=true`, `final_acceptance_transaction_committed=true`, `final_acceptance_post_commit_reread_verified=true`, `final_acceptance_content_verified=true`, `final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_post_read_evaluation.verified=true`·`failures=[]`·`mismatch_reasons_is_list=true`·`separate_record_consistent=true`·`record_valid=true`·`execution_state_ok=true`, `final_acceptance_post_state.confirmed=true`(checks 4/4), `ledger_events` 마지막 `FINAL_ACCEPTANCE_CONFIRMED`(seq 11), `final_acceptance_record` 해시 5종 바인딩, `go_persistent_verification.ok=true`, `final_trust_verdict=PASS`, `generated_equals_disk_bytes=true`, `disk_evidence_revalidated=true`, 독립 비교, `synthetic_only=true`·`real_execution=false`·`approval_issued=false`, 실제 진입 영구 차단 |
| `preservation_800_and_incident_record_review` | 800 보존·사고 기록·경계 | `preservation-comparison.json` 관리상 합계 **800엔트리 / 37,826,400B** `changed/missing/added=0/0/0`(기존 598 27,956,627B·R1 28 1,098,989B·R2 32 1,403,369B·R3 35 1,616,811B·R4 35 1,782,078B·R5 37 1,908,761B·R6 35 2,059,765B 각각 identical), 시험 구간 21:06:42~21:12:00 KST(318초), `post-validation.json`(`FINAL_800_POST_VALIDATION`, REB7-OBS-01 최종 관측) 800/800 `0/0/0`·after_total_800 `{800, 37,826,400}`·관측 21:14:45.567~21:14:46.431 KST·`observation_started_after_last_other_artifact=true`, `claim_scope.proven_whole_period_no_change_warranty=false`, `final-validation.json` `all_valid=true`·`issues=[]`, 원본 bridge-01 20/20·R1 27/27·R2 31/31·R3 34/34·R4 34/34·R5 36/36·R6 34/34, R2 08:49 KST R1 4파일 덮어쓰기 사고 기록 보존(`R2_WRITE_INCIDENT_RECORD`, `original_write_prohibition_complied=false`)·**R3/R4/R5/R6/R7 신규 사고 0건**, `d03_isolated=true`, `/workspace/dart` 무변경, 실제 제품 663건 0회, 추가 비용 `$0`, `approval_issued=false`·`REAL_EXECUTION_LAYER_READY=False`·`PRE_A=NOT_RUN`·`EXECUTION=BLOCKED` |
| `regression_and_trace_consistency_review` | 시험 238·추적·기대값 갱신 | `test-results.json` **238/238 PASS / 0 FAIL**, `preserved_221_ids_preserved=true`(레거시 66·102·130·164·190·204·221 전원 보존), `registered_ids_match_plan=true`, R7 신규 17(`R7-OWN-01~04`·`R7-CLN-01~06`·`R7-FA-01~05`·`R7-POST-01~02`), 기대값·설명 갱신 내역, `trace-consistency-check.json` `all_consistent=true`·`plan_equals_results=true`·`results_equals_trace=true`·`preserved_221_ids_present=true`·`r7_new_ids_present=true`·`missing_requirement_keys=[]`·`result_failed_ids=[]`, `requirements-trace.json` 요구 키 **227개**, 카운터 전부 0·`counter_provenance` 4분류·`audit_measured` |

### 2.6 시험 매트릭스 확인 포인트 (238/238)

- `test-results.json`(schema `reb.r7.test-results.1`): **총 238 / PASS 238 / FAIL 0**, `all_pass=true`, `preserved_221_ids_preserved=true`(레거시 66·102·130·164·190·204·221 전원 보존), `registered_ids_match_plan=true`, 실행 시각 `2026-12-30T21:11:08~21:11:54+09:00`, `output_root_guard.required_arg="--output-root"`·`guard_runs_before_first_write=true`.
- 레거시 66개 식별자 유지: `A-01~06` 6건 · `B-01~13` 13건 · `C-01~12` 12건 · `D-01~14` 14건 · `F-01~07` 7건 · `G-01~08` 8건 · `R-01~05` 5건 · `Z-01` 1건.
- R1 신규 36개(레거시 102 ID 전원 유지): RE-01~06(6) · RB-01~06(6) · RC-01~06(6) · RF-01~08(8) · RI-01~10(10).
- R2 신규 28개: AP-01~08(8) · SG-01~08(8) · EV-01~08(8) · TR-01~04(4).
- R3 신규 34개: OUT-01~06(6) · PA-01~05(5) · TS-01~03(3) · GO-01~05(5) · FT-01~06(6) · REC-01~04(4) · DEP-01~03(3) · POST-01~02(2).
- R4 신규 26개(기존 164 ID 전원 보존): PA-06~10(5) · TS-04~06(3) · FT-07~12(6) · CF-01~04(4) · AR-01~03(3) · OUT-07~10(4) · POST-03(1).
- R5 신규 14개(기존 190 ID 전원 보존): OUT-11~15(5) · TS-07~10(4) · FT-13~15(3) · POST-04~05(2).
- R6 신규 17개(기존 204 ID 전원 보존): `R6-OWN-01~05`(5) · `R6-CLN-01~03`(3) · `R6-FA-01~05`(5) · `R6-REC-01~03`(3) · `R6-SEQ-01`(1).
- **R7 신규 17개**(기존 221 ID 전원 보존): `R7-OWN-01~04`(4) · `R7-CLN-01~06`(6) · `R7-FA-01~05`(5) · `R7-POST-01~02`(2).
- 기존 221개 ID 중 기대값·픽스처·설명을 갱신한 시험(보고, **의미 있는 기대값 변경 다수 + 설명·계획 수치 갱신**): `OUT-11`·`OUT-12`·`OUT-13`·`OUT-14`·`OUT-15`·`R6-OWN-04`·`R6-CLN-01~03`·`OUT-09`·`OUT-01`·`TR-04`·`POST-01`·`POST-05`·`RE05`·`RI-02`·`RI-09`·`DEP-02`·`DEP-03`. 구체 내역은 보고서 §2와 `requirements-trace.json`에 있습니다. 레거시 ID·의미는 보존.
- 시험 카운터: `real_approval_issued=0`, `real_product_execution_count=0`, `real_pre_a_measurement_count=0`, `l3_applied_count=0`, `original_chmod_count=0`, `network_calls=0`, `synthetic_only=true`, `synthetic_temp_root_cleanup_remaining=0`; 각 카운터 출처는 `counter_provenance`(4분류)와 `audit_measured`(`socket_connect_calls=0`, `chmod_calls=0`, `chmod_protected_calls=0`)에 기재.
- `trace-consistency-check.json`: `plan_equals_results=true`, `results_equals_trace=true`, `expected_total=238`, `results_total=238`, `legacy_66_ids_present=true`·`legacy_102_ids_present=true`·`preserved_130_ids_present=true`·`preserved_164_ids_present=true`·`preserved_190_ids_present=true`·`preserved_204_ids_present=true`·`preserved_221_ids_present=true`, `r5_new_ids_present=true`·`r6_new_ids_present=true`·`r7_new_ids_present=true`, `required_requirement_keys_present=true`, `missing_requirement_keys=[]`, `result_failed_ids=[]`, `all_consistent=true`.
- `requirements-trace.json`: 요구 키 **227개** (`REB7-N01`·`REB7-N02`·`REB7-N03`·`REB7-OBS-01`·`REB7-OBS-02`·`R7-OWN01~04`·`R7-CLN01~06`·`R7-FA01~05`·`R7-POST01~02`·`R6-*`·`REB6-*`·`R5-*`·`REB5-*`·`R4-*`·`REB4-*`·`R3-*`·`REB3-*`·`REB2-*`·`R2-*` 등), 시험 238건 전원 매핑·`all_pass=true`.
- `test-log.txt`: 시험별 PASS/FAIL 로그(31,088B, 시작 헤더 1 + 시험 238).

### 2.7 경계·미확인·정직 표기 확인

- `approval_issued: false` / `REAL_EXECUTION_LAYER_READY=False` / `REAL_EXECUTION_LAYER=NOT_READY` / `PRE_A=NOT_RUN` / `EXECUTION=BLOCKED` — 어떤 R7 산출물도 실제 실행 승인이 아님을 확인해 주세요.
- 실제 제품 `663건` = **`NOT_RUN`(0회)**, `ELR1-F07-G1~G5`·`TR-GATE-01~05` = `UNCONFIRMED`(0/5) 상태가 유지되는지 확인해 주세요.
- 운영용 HK 승인 채널 진본성 검증 수단 미연결(`UnconnectedAuthenticityPlugin` 기본 fail-closed) — `ALLOW_REAL_DISPATCH` 생성 0건·`approval_issued=false`가 유지되는지 확인해 주세요.
- `d03_isolated: true`, `d03_mixed: false`, `/workspace/dart` 무변경, 실제 제품 실행 0, 외부 발송·AI 호출 0건, 추가 비용 `$0`.
- **투명 기재 ①(08:49 KST 사고 이력 유지 + R3/R4/R5/R6/R7 신규 사고 0건)**: 2026-12-30 08:49 KST R2 초기 시험 실행기가 R1 폴더 4파일을 덮어쓴 사고를 삭제·축소하지 않고 `bridge_output_guard.R2_WRITE_INCIDENT_RECORD`·R7 보고서·이 요청서에 유지했습니다(`original_write_prohibition_complied=false`·`incident_disclosed=true`·`byte_restore_reported=true`). R1 복원 후 `SHA256SUMS` 27/27 OK, R2 `31/31 OK`, R3 `34/34 OK`, R4 `34/34 OK`, R5 `36/36 OK`, R6 `34/34 OK`, R1·R2·R3·R4·R5·R6·기존 598 모두 전후 동일입니다. **R3·R4·R5·R6·R7 작업 중 보호 대상 쓰기는 0건**(`changed/missing/added=0/0/0`)이며, 가드 시험은 임시 더미 디렉터리와 검사 전용 경로만 사용했습니다(R7-OWN·R7-CLN·OUT-11~15, subprocess rc 78 확인). REB7-N01·N02·N03은 정적 결함이었고 실제 신규 보호 파일 손실은 관측되지 않았습니다.
- **투명 기재 ②(R3 시작 시각 정오표)**: R3 보고서의 시험 시작 시각 13:01:15 KST는 오기이며, 원시 기록(`test-results.json` `started_at_kst` `2026-12-30T13:01:11+09:00`, `test-log.txt` 첫 줄 `13:01:11.408`) 기준 **13:01:11 KST**가 정확합니다(R3 종료 시각 13:02:09 양쪽 일치). R3 원본 파일은 수정하지 않았고 R4·R5·R6·R7에서도 그대로 유지합니다. `bridge_output_guard.R3_START_TIME_ERRATA`·R4 보고서 §8에 정오표로 기록되어 있습니다.
- **투명 기재 ③(R4 N06 계측 필드 정오표)**: R4 `pre-fix-counterexamples-r4.json` 원본은 **수정하지 않았고**(sha256 `e219824b2123d5955f13a9c9031a3c7af455b840221483c1f42c7982aa41606d`, R4 `SHA256SUMS.txt` 핀 일치), R5의 신규 `r4-counterexample-field-errata.json`·`bridge_output_guard.R4_N06_COUNTEREXAMPLE_FIELD_ERRATA`·R5 보고서 §8 기록을 R7에서도 그대로 유지합니다. `POST-04` 시험이 R5 산출물 기준선으로 검증합니다.
- **투명 기재 ④(종료 코드 계약 0/2/78)**: rc 0=OK, rc 2=CLI_USAGE_ERROR(argparse 필수 인자 누락 — 검사·쓰기 전), rc 78=POLICY_DENIED(보호/비허용/위험 대상 — guard 거부)로 의미를 구분해 `EXIT_CODE_CONTRACT`로 문서화되어 있습니다(REB4-OBS-01 유지).
- **투명 기재 ⑤(800 관측 구간·최종 관측)**: `preservation-comparison.json`의 대조는 `21:06:42~21:12:00 KST`(318초) 시험 구간 전후 두 시점 관측이며, `post-validation.json`은 모든 R7 산출물 생성 후 별도 마지막 단계(`21:14:45.567~21:14:46.431 KST`)의 최종 800 사후 대조입니다. 둘 다 `proven_whole_period_no_change_warranty=false` — 전 작업 기간 연속 무변경 보증이 아닙니다. 800엔트리 / 37,826,400B는 중복 미제거 관리 집계(기존 765 = 598 + R1 28 + R2 32 + R3 35 + R4 35 + R5 37, + R6 35)이며 신규 동결 범위 승인이 아닙니다.
- **투명 기재 ⑥(기대값·설명 재검토)**: R7는 R7 의미 변경에 따라 `OUT-11`~`OUT-15`·`R6-OWN-04`·`R6-CLN-01~03` 등의 기대값을 변경하고 `OUT-09`·`OUT-01`·`TR-04`·`POST-01`·`POST-05`·`RE05`·`RI-02`·`RI-09`·`DEP-02`·`DEP-03`의 설명·수치·키를 갱신했습니다. 같은 시험 ID를 유지했으며 시험 삭제·ID 제거는 없습니다. 보고서 §2와 `requirements-trace.json`에 명시했습니다.
- **투명 기재 ⑦(카운터 출처)**: 0 카운터는 일괄 선언값이 아니라 4분류(`MEASURED`/`CODE_PATH_BLOCKED`/`DECLARED`/`UNOBSERVED`)로 출처를 표기했습니다.
- **투명 기재 ⑧(R7 정리 정책 — 대안 A)**: R7는 불확실 잔존을 자동 삭제하지 않고 **자동 삭제 자체를 포기**해 보존·보고하는 fail-safe 정책을 채택했습니다(`prefer_preserve_and_report_over_unproven_automatic_deletion=true`, `delete_mechanism=NONE — NO_RENAME_NO_UNLINK_NO_CHMOD`, `quarantine_restore_performed=false`). `REMOVED_VERIFIED`는 분류기 계약으로만 존재하며 실패 정리 경로에서 호출되지 않습니다. 정상 시험 영역 정리는 러너 Z-01의 별도 정책입니다.
- **투명 기재 ⑨(R7 앵커 유효 범위)**: `WORK_UNIT_ANCHOR_POLICY`의 앵커는 프로세스-로컬 모듈 인스턴스 단위입니다 — 모듈 reload·새 프로세스·새 활성화 시 이전 소유권 기록은 전부 무효이며 앵커 간 이전은 불가합니다.

## 3. 제출 사실 요약 (검증 대상 진술)

아래 수치는 이번 R7 제출물이 주장하는 값이며, 독립 검토 대상입니다.

- **교정 범위(R7-A~R7-D)**: R7-A 활성 작업 단위 앵커 고정(`REB7-N01`) / R7-B 불확실 삭제 포기·보존·보고 fail-safe(`REB7-N02`, 대안 A) / R7-C 사후 확정 평가 의미적 일치 강제(`REB7-N03`) / R7-D 최종 관측 마지막 단계(`REB7-OBS-01`)·`OUT-09` 명칭 최신화(`REB7-OBS-02`).
- **교정 전 반례 재현**: **5/5 재현** (`pre-fix-counterexamples-r7.json`, 7,954B; R6 35파일 `SHA256SUMS.txt` 34/34 일치·무변경·aggregate `0e4c8e7f21b54f405eb7ee443465c49472fb60c38bcffb4d6a35693a35debc4c`, R5 36/36, R4 34/34, R3 34/34, R2 31/31, R1 27/27 일치, `r6_originals_untouched=true`, `prefix_temp_root_residue=0`).
- **교정 후 전체 시험**: **238/238 PASS · 0 FAIL** (`test-results.json`, 256,125B; `test-log.txt`, 31,088B), 기존 221 ID 전원 보존 + R7 신규 17, 시험 카운터 전부 0(출처 4분류), `synthetic_only=true`.
- **요구 추적**: `requirements-trace.json`(49,652B) 요구 키 227개, 시험 238건 전원 `all_pass=true`; `trace-consistency-check.json`(691B) `all_consistent=true`(계획 238 = 결과 238 = 추적 238, 레거시 102·보존 130·164·190·204·221 ID 전원, `REB7-*`·`R7-*` 요구 키 전원).
- **합성 통합 파이프라인 1회 시험**: `synthetic-pipeline-trial.json`(47,314B) — `mode=SYNTHETIC_TEST`, `synthetic_only=true`, `real_execution=false`, `approval_issued=false`, `execution_id=EXEC-SYNTH-TRIAL-R7`, `decision=SYNTHETIC_VALIDATION_PASS`, `completed=true`, `final_state=COMPLETED`, `ledger_states=[REQUESTED, VALIDATED, AUTHORIZED, DISPATCH_MARKED, RUNNING, RESULT_CAPTURED, VERIFIED, COMPLETED]`, `pre_completion_verification.confirmed=true`, `final_acceptance_confirmed=true`, `final_acceptance_confirmation_recorded=true`, `final_acceptance_transaction_committed=true`, `final_acceptance_post_commit_reread_verified=true`, `final_acceptance_content_verified=true`, `final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_post_read_evaluation.verified=true`, `final_acceptance_post_state.checks` 4/4, `ledger_events` 11개(마지막 `FINAL_ACCEPTANCE_CONFIRMED`, seq 11), `final_acceptance_record`(증거 sha256 `a0e3e51b30f9aab692b08d32c0c12e1906190fa3d9706db15afa23935523922d`, 결과 sha256 `5c1c38955abcebe06f3c8eb3f92f05840b127b0d6cf68c3760afa1967eebb976`, 봉인 영수증 sha256 `058ea1f1de9c94f18317cc8a1b73f018806cd46ba06ed7087e219415c7dc74e7`, 명령 핀 sha256 `82fe13954a5a48d4c01366d667976b4ce1b1966e66c2658ebdc9391c1b462b8b`, 승인 sha256 `09a1498ce6e653394783b496cc3d785168a1da107f4eb169b8432312ff9bb471`, `confirmation_event_seq=11`, `confirmed_at_utc=2026-12-30T12:13:06.897397Z`), 증거 `final_trust_verdict=PASS`, `generated_equals_disk_bytes=true`, `disk_evidence_revalidated=true`, 독립 비교, 샌드박스 종료 후 삭제.
- **보존 검증(800엔트리)**: `preservation-comparison.json`(11,739B) — 기존 598(27,956,627B) + R1 28(1,098,989B) + R2 32(1,403,369B) + R3 35(1,616,811B) + R4 35(1,782,078B) + R5 37(1,908,761B) + R6 35(2,059,765B) = **관리상 합계 800엔트리 / 37,826,400B**(중복 미제거), `total_changed=0`·`total_missing=0`·`total_added=0`·`all_identical=true`; `observation_window` 21:06:42~21:12:00 KST(318초), `claim_scope.proven_whole_period_no_change_warranty=false`; `post-validation.json`(15,198B, `FINAL_800_POST_VALIDATION`) 별도 마지막 단계 최종 800 사후 대조 `800/800`, `0/0/0`, `all_identical=true`(관측 21:14:45.567~21:14:46.431 KST, `observation_started_after_last_other_artifact=true`, `last_other_artifact=final-validation.json`); 원본 bridge-01 `SHA256SUMS.txt` 20/20 OK·파일 수 21 유지, R1 `27/27`·28, R2 `31/31`·32, R3 `34/34`·35, R4 `34/34`·35, R5 `36/36`·37, R6 `34/34`·35 유지.
- **출력 루트 강제 가드**: `bridge_output_guard.py`(60,486B) — `--output-root` 필수, 허용 루트 2곳(`/workspace/downloads/iaas-real-execution-bridge-01-r7`, `/workspace/.tmp/iaas_bridge_01_r7`) 외 rc 78 hard-fail, `guarded_create_text()` O_EXCL·`verify_open_file_object()`(dev/ino·`/proc/self/fd`), `WorkUnitAnchor`·`_ACTIVE_WORK_UNIT_ANCHOR`·`evaluate_work_unit_claim()`·`WORK_UNIT_ANCHOR_POLICY`, `FILE_OBJECT_CLEANUP_POLICY` 대안 A·`_cleanup_created_file()` 무삭제 관찰·`classify_cleanup_status()`, `EXIT_CODE_CONTRACT`(0/2/78), `R2_WRITE_INCIDENT_RECORD`·`R3_START_TIME_ERRATA`·`R4_N06_COUNTEREXAMPLE_FIELD_ERRATA` 보존.
- **실행 의존성 매니페스트**: `execution-input-manifest.json`(26,573B) — schema `reb.r7.execution-input-manifest.1`, `cb_final_pin_sets` 3집합(`new_frozen_scope_approved=false`), R7 AST import closure 9 + 명시 비-AST 3 = 관리 **12파일 / 506,753B**, `r3_dependency_relationship`(`r7_ast_import_closure_count=9`·`r7_managed_total=12`·`r5_managed_total=12`), `r7_correction_tool_set`(검증·교정 도구 8파일, `TOOL_NOT_EXECUTION_INPUT` — 실행 의존 집합 아님), legacy 4집합 참조, 원위치 측정 대상 VERIFICATION_SET 64 / PRE-A 387(21,272,165B) / CB-FINAL `CB_FINAL_TRUST_BASELINE_5`·`CB_FINAL_RUNTIME_MEASURE_5`.
- **최종 검증**: `final-validation.json`(18,764B) — `all_valid=true`, `issues=[]`, 전 파일 UTF-8 텍스트(32파일 2,172,442B — 최종 검증·체크섬 생성 전 기준), 임시 잔존 0, 시험 238/238, 원본 20/20, R1 27/27, R2 31/31, R3 34/34, R4 34/34, R5 36/36, R6 34/34, 보존 800 동일, `final_post_validation_step.pending_after_this_file=true`(OBS-01 순서).
- **원본 체크섬**: `bridge-01-r7/SHA256SUMS.txt` 34항목 `sha256sum -c` **34/34 OK**, 자기 제외 비순환.
- **경계**: `d03_isolated=true`, `d03_mixed=false`, `/workspace/dart` HEAD 무변경, 실제 제품 663건 0회, 외부 발송·AI 호출 0건, 추가 비용 `$0`.

## 4. 제한·경계

- **승인 발급·승인 주장 금지**: `approval_issued`는 항상 `false`입니다. `00-CASE-MANIFEST.json`의 `approval_issued`도 `false`이며, 이 폴더의 어떤 파일도 실제 실행 승인이 아닙니다.
- **실제 제품 663건(및 일부) 실행 0회**: R7의 모든 시험은 **합성 검증 + 정적 검증**이며 실제 제품 경로·실 사용자 데이터·실 도메인에 접촉하지 않았습니다.
- **실제 실행 경로 영구 차단**: `run_real_execution_request()`는 `REAL_EXECUTION_LAYER_READY=False` 모듈 상수로 `REAL_EXECUTION_LAYER_NOT_READY` 차단합니다. 운영용 HK 승인 채널 진본성 검증 수단은 아직 HK가 지정·연결하지 않았습니다.
- **실제 경로 승인 미완(`PENDING_HK`)**: EXEC-PRE-R1 제안 경로와 브릿지 승인 슬롯 루트는 승인 전이며 아무것도 생성되지 않았습니다.
- **실제 후보 4종의 `BOUNDED_FILE_WRITE` 상한**: HK가 승인 리소스 한도에서 확정해야 하며 현재는 합성 시험 값(64KiB)만 사용했습니다.
- **교정 전 반례 5건과 238개 시험은 제출자(합성·정적) 실행 기록**이며 Astra 독립 재실행 결과가 아닙니다.
- **보존 검증 범위**: 관측 시점(21:06:42~21:12:00 KST 시험 구간 및 21:14:45.567~21:14:46.431 KST 별도 마지막 관측) 파일별 SHA-256 동일성과 기존 기록 핀 일치이며, 전 작업 기간 연속 무변경 보증은 아닙니다. 800엔트리 / 37,826,400B는 중복 미제거 관리 집계입니다.
- **08:49 KST 사고 기록 보존**: R1 폴더 4파일 덮어쓰기 이력과 즉시 바이트 복원(R1 `SHA256SUMS` 27/27 OK)을 `R2_WRITE_INCIDENT_RECORD`·보고서·매니페스트·이 요청서에 그대로 유지했습니다. R3·R4·R5·R6·R7 신규 사고 0건입니다.
- **R3 시작 시각 정오표**: R3 원본은 수정하지 않았고, R3 보고서 13:01:15 KST는 오기이며 원시 기록 기준 13:01:11 KST가 정확합니다(R4 보고서 §8·`R3_START_TIME_ERRATA`·R5·R6·R7에서 유지).
- **R4 N06 계측 필드 정오표**: R4 원본은 수정하지 않았고, R5 신규 기록 `r4-counterexample-field-errata.json`·상수·보고서 §8을 R7에서도 유지합니다.
- **원본 bridge-01 21파일 참조**: 원본 `IAAS-REAL-EXECUTION-BRIDGE-01` 21파일은 공개 게시되어 있지 않습니다. R6 기준선 35파일은 `iaas-bridge-01-r6-pilot-016/`(커밋 `1ab1a83d3ce99cc60be1da25980cbe36a8fd94a1`)에, R5 기준선 37파일은 `iaas-bridge-01-r5-pilot-015/`(커밋 `b7bcbc0f35e047aa045d16ffeb8e8bb48d13fdfb`)에, R4 기준선 35파일은 `iaas-bridge-01-r4-pilot-014/`(커밋 `a5ca83bafc0114a5dc1514fa08c642cdf176cada`)에, R3 기준선 35파일은 `iaas-bridge-01-r3-pilot-013/`(커밋 `168c6ab607967c41d6028732e1d30f0ca11fcf72`)에, R2 기준선 32파일은 `iaas-bridge-01-r2-pilot-012/`(커밋 `344143b46c63f3def206c5ed190008d0cd5a9b26`)에, R1 기준선 28파일은 `iaas-bridge-01-r1-pilot-011/`(커밋 `16bcc23daa001e413aee335889c8159c67b05054`)에 공개되어 있습니다. 원본이 필요하면 `additional_material_requests`로 요청해 주세요.
- **GitHub 본문 접근 차단 시**: 이 문서·보고서 본문을 raw URL로 읽지 못하면 HK가 게시본 38파일 전체를 담은 **단일 원문 번들**(`all38.zip`, 게시 파일과 바이트 동일)로 병행 전달합니다.
- 회신은 hk가 Pickle 채팅에 원문 그대로 붙여넣어 전달합니다. 본문 보고서 + 맨 끝 JSON 블록을 한 덩어리로 그대로 주세요.
- 이 게시물은 **IAAS 전용**입니다(`d03_isolated: true`, `d03_mixed: false`, `D-03` 폴더·파일 무접촉).

---

## 5. 상세 보고서 본문 원문 (`bridge-01-r7/00-BRIDGE-01-R7-REPORT.md` 바이트 그대로)

# IAAS-REAL-EXECUTION-BRIDGE-01-R7 — 제한 교정·통합시험 보고서

- 대상: Astra Round 7 독립 기술 재검토(`IAAS-BRIDGE-01-R6-PILOT-016-R7`, Handover v14.6, 판정 `FAIL — TARGETED R7 CORRECTION REQUIRED`)의 차단 지적 3건(`REB7-N01` High · `REB7-N02` High · `REB7-N03` Medium) + 비차단 관측 2건(`REB7-OBS-01` · `REB7-OBS-02` Low)
- 작업 단위: `IAAS-REAL-EXECUTION-BRIDGE-01-R7` (Astra §16 권고 교정 단위)
- 산출물 경로: `/workspace/downloads/iaas-real-execution-bridge-01-r7/` (**35파일**, `SHA256SUMS.txt` 34/34 OK)
- 보호 기준선: **800엔트리 / 37,826,400 B** (기존 765 + R6 35) 변경·누락·추가 **0/0/0** — 시험 구간 대조 + 최종 `FINAL_800_POST_VALIDATION` 관측 양쪽
- 합성 회귀: **238/238 PASS / 0 FAIL** (기존 221개 ID 전원 보존 + R7 신규 17건)
- 교정 전 반례: **5/5 재현** (`REB7-N01` · `N02` · `N03` · `OBS-01` · `OBS-02`)
- 경계 유지: `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=False`, `PRE_A=NOT_RUN`, `EXECUTION=BLOCKED`, 실제 제품 `663건 NOT_RUN`, `D-03` 완전 분리, `/workspace/dart` 무변경

---

## 1. 지적별 교정 내역

### REB7-N01 (High) — 활성 작업 단위를 가드 내부 독립 신뢰 기준으로 고정 (`R7-A`)

**원본 결함**: R6는 작업 단위(`work_unit_id`)를 호출자가 인자로 전달하고, 그 값이 생성 기록·교체 권한의 근거로 쓰였다. 가드 내부에 "활성 작업 단위"를 고정한 신뢰 기준이 없어, 다른(비활성) 작업 단위가 같은 ID 문자열을 주장하거나 호출자가 임의의 작업 단위 ID를 넘겨도 권한이 성립했다.

**교정 (`bridge_output_guard.py`)**:
- `WorkUnitAnchor` 클래스(L170) 도입 — 모듈 import 시 **가드 내부에서 단 한 번** 생성되는 `_ACTIVE_WORK_UNIT_ANCHOR = WorkUnitAnchor(WORK_UNIT_ID, "R7", …)`(L199). 권한의 근거는 **앵커 객체 동일성 + import마다 생성되는 무작위 `activation_token`**이며 `work_unit_id` 문자열은 표식일 뿐이다.
- `evaluate_work_unit_claim()`(L226): 호출자의 `work_unit_id` 인자·`work_unit_anchor` 객체는 **CLAIM ONLY** — 불일치면 거절, 일치해도 아무 권한을 더하지 않는다.
  - 비활성 작업 단위 ID 문자열 주장 → `WORK_UNIT_CLAIM_NOT_ACTIVE` (생성) / `WRITE_REPLACE_OWNERSHIP_OTHER_WORK_UNIT` (교체)
  - **같은 활성 ID 문자열을 반복하는 비활성 앵커 객체** → `WORK_UNIT_CLAIM_INACTIVE_ANCHOR` (생성) / `WRITE_REPLACE_OWNERSHIP_INACTIVE_ANCHOR` (교체) — 문자열 동등성만으로 권한을 부여하지 않음
- 소유권 레지스트리 기록을 `(path, dev, ino, work_unit_id, activation_token, anchor_active=True)`에 결속(`_create_guarded` L784, `guarded_replace_text` L888). 레지스트리 기록의 문자열이 활성 ID와 같아도 **활성 앵커 토큰이 아니면** refuse.
- `WORK_UNIT_ANCHOR_POLICY`(L204)에 **유효 범위·폐기 조건** 명시: 프로세스-로컬(가드 모듈 인스턴스), 앵커 토큰에 결속, 모듈 reload·새 프로세스·새 활성화 시 전 기록 무효, 앵커 간 이전 불가.
- 이전/비활성 작업 단위 기록 시험은 **시험 전용 fixture 경계**로 분리: `_fixture_inactive_work_unit_anchor()`(L248) · `_fixture_register_inactive_anchor_ownership_record()`(L271, R7 tmp 밖 경로는 `TEST_FIXTURE_OUTSIDE_R7_TMP_ROOT`로 거절; 생산 경로에서 호출하지 않음).
- 교체 개방 후 예외 시 FD 수명: `guarded_replace_text`는 열린 fd를 `finally`에서 닫고, 예외에 `replace_fd_closed_in_finally`를 부착한다.

### REB7-N02 (High) — 불확실 삭제 포기·보존·보고 fail-safe (`R7-B`, Astra 권고 대안 A)

**원본 결함**: R6는 격리 파일 FD 신원 검증 후 최종 삭제를 **이름(qname) 기반 `unlinkat`**으로 수행했다. 검증(fd)과 삭제(이름)가 서로 다른 식별 수단이어서, 그 사이 qname이 바뀌면 다른 객체가 삭제될 수 있었고(교정 전 반례에서 실제로 이름 기반 삭제가 외부 객체를 지우고도 `removed=True` 보고), 격리·복원의 이름 부재 확인↔rename 사이에도 일체성 공백이 있었다.

**교정 (`bridge_output_guard.py`)** — Astra 권고 **대안 A** 채택:
- `FILE_OBJECT_CLEANUP_POLICY`(L118): `prefer_preserve_and_report_over_unproven_automatic_deletion: True`, `automatic_deletion_of_failed_artifact: "ABANDONED_NEVER_PERFORMED (name-based unlink cannot be bound atomically to the verified file object)"`, `delete_mechanism: "NONE — NO_RENAME_NO_UNLINK_NO_CHMOD …"`, `quarantine_restore_performed: False`.
- `_cleanup_created_file()`(L641)는 이제 **아무것도 rename/unlink/restore/chmod 하지 않는다**. 단일 정리 소유자로서 (1) 생성 fd를 닫고, (2) dirfd(`O_DIRECTORY|O_NOFOLLOW`)로 고정한 부모에서 **읽기 전용** `lstat(name, dir_fd=dirfd, follow_symlinks=False)`으로 상태만 관찰한다.
  - 결과: `outcome="PRESERVED_UNCERTAIN"`, `delete_status="DELETE_NOT_ATTEMPTED"`, `delete_attempted=False`, `automatic_deletion_performed=False`, `independent_confirmation_required=True`, `preservation_observation` ∈ {`PATH_HOLDS_OUR_OPENED_OBJECT`, `PATH_HOLDS_OTHER_OBJECT`, `PATH_NOW_SYMLINK`, `PATH_NOT_REGULAR_FILE`, `PATH_MISSING_NOT_REMOVED_BY_THIS_CLEANUP`, `OBSERVATION_UNAVAILABLE`, `OPENED_IDENTITY_UNAVAILABLE`, …}
  - 링크 수 이상: `link_count_observation`·`link_count_anomaly` 기록, `preservation_observation`에 `|LINK_COUNT_ANOMALY_OBSERVED` 부착 — 제거 성공으로 승격하지 않음.
- `classify_cleanup_status()`(L297): 권고 상태 집합 `DELETE_NOT_ATTEMPTED / DELETE_FAILED / DELETE_RESULT_UNCONFIRMED / REMOVED_VERIFIED / PRESERVED_UNCERTAIN` 분류기(삭제 호출 실패와 사후 확인 실패 구분). `REMOVED_VERIFIED`는 **정상 링크 수(1→0) + 경로 부재**일 때만이며 링크 수 이상은 승격하지 않는다.
- 이름 기반 격리·삭제 헬퍼(`_quarantine_entry`, `_unlink_quarantined`)는 제거 — rename 자체가 없어 기존 객체 덮어쓰기·임의 복원 충돌이 성립하지 않는다.
- 정상 시험 영역 정리는 별도 정책(러너 Z-01이 합성 tmp 루트 전체를 삭제)으로 분리.

### REB7-N03 (Medium) — 사후 확정 평가의 의미적 일치 강제 (`R7-C`)

**원본 결함**: R6 평가기는 `confirmed`·`checks`만 보고 성공을 판정했다 — `record_present=False`, 비완료 상태, 비정상 사유, 깨진 `record` 구조를 VERIFIED로 승격하고, 비-list `mismatch_reasons`를 빈 배열로 **정규화**했으며, `bridge_ledger.recover()`는 `confirmed is True`만으로 `completion_accepted=True`를 반환했다.

**교정**:
- `bridge_ledger.py` — 단일 의미 계약 `evaluate_final_acceptance_state(fa_state, *, execution_state, separate_record, execution_id)`(L213) 신설. 성공(`verified=True`)은 다음 **전부** 충족일 때만:
  1. 입력이 유효한 객체(dict)
  2. 대상 실행 상태가 `COMPLETED` (fa_state 상태 + 별도 execution_state 인자, 둘 다)
  3. `record_present`가 명시적 `True`
  4. `record` 유효 구조(8개 필수 필드, sha256 64-hex, `confirmation_event_seq` int, 시각 비어있지 않음)
  5. `reason == FINAL_ACCEPTANCE_CONFIRMED_RECORD_PRESENT`
  6. `confirmed is True`
  7. 필수 4검사 존재
  8. 모든 검사값 `is True`
  9. `mismatch_reasons`가 **실제 list이면서 빈 배열** — 누락/비-list는 즉시 `MISMATCH_REASONS_NOT_LIST` 실패이며 **[]로 정규화하지 않는다**(원값 그대로 보존)
  10. 별도로 읽은 확정 행(`separate_record`)이 평가 대상 `record`와 모든 레코드 필드에서 일치하고 `execution_id`가 결속됨
- `bridge_ledger.py` `recover()`(L1220)·`verify_integrity()`가 이 평가기를 사용: 모순 반환은 수용 거절(`completion_accepted=False`, `final_acceptance_confirmed=False`, `auto_rerun_allowed=False`, `approval_reuse_allowed=False`, `final_acceptance_evaluation_failures` 전파).
- `bridge_pipeline.py` `evaluate_final_acceptance_post_state()`(L77)가 위 계약에 위임하고, 사후 재조회 블록에서 **별도로 읽은 `post_dump`의 `final_acceptance` 행·execution 상태·execution_id를 함께 전달**한다. `final_acceptance_mismatch_reasons`는 원값 그대로 전파(비-list를 []로 정규화하지 않음)하고 `final_acceptance_mismatch_reasons_is_list`·`final_acceptance_evaluation_failures`를 기록.
- 시험 전용 fault 6종 추가(`R7_POST_CONFIRM_FAULTS`, L164): `…RECORD_PRESENT_FALSE`, `…MISMATCH_REASONS_MALFORMED`, `…REASON_ABNORMAL`, `…STATE_NOT_COMPLETED`, `…RECORD_STRUCTURE_BAD`, `…SEPARATE_ROW_MISMATCH`.

### REB7-OBS-01 (Low) — 최종 보존 대조를 모든 후속 산출물 생성 이후로 (`R7-D`)

- `post_validate_r7.py`(`FINAL_800_POST_VALIDATION`)가 **모든 R7 산출물**(시험 결과·preservation-comparison·pre-fix 반례·합성 trial·의존성 매니페스트·보고서·`final-validation.json`) 생성이 끝난 **뒤 마지막 관측 단계**로 실행된다.
- `post-validation.json`에 `observation_interval`(관측 시작·종료 KST/epoch/구간 설명)과 `obs01_observation_after_all_other_artifacts`(선행 R7 산출물 전수 목록·mtime, `last_other_artifact`, `latest_other_artifact_mtime_epoch ≤ observation_started_epoch` 판정, `observation_started_after_last_other_artifact=True`, 관측 후 생성 예정 파일은 `SHA256SUMS.txt`(체크섬 매니페스트, 보호 800엔트리 무접촉)뿐임을 명시)을 기록했다.
- `finalize_r7_validation.py`는 **관측 전제 순서 검사**를 내장: `final-validation.json` 생성 시점에 `post-validation.json`이 아직 없어야 하며(`POST_VALIDATION_EXISTS_BEFORE_FINALIZE_VIOLATES_OBS01_ORDER`), `final-validation.json`은 이 순서를 `final_post_validation_step.pending_after_this_file=true`로 남긴다.
- `compare_r7_preservation.py`의 단계 구분도 "시험 실행 구간 관측"과 "최종 사후 대조(별도 단계, REB7-OBS-01)"로 갱신.

### REB7-OBS-02 (Low) — `OUT-09` 시험 등록 설명·로그 명칭 최신화 (`R7-D`)

- `OUT-09` 등록 설명을 실제 검사 대상 `post_validate_r7.py`에 맞춰 갱신(`post_validate_r5` 잔존 제거, 추적 키 `REB7-OBS-02` 부여). 시험 본문의 static 검사 목록도 `post_validate_r7.py`·`capture_r7_…`·`compare_r7_…`·`finalize_r7_…`·`run_bridge_r7_tests.py`로 최신화.
- `test-log.txt`의 OUT-09 PASS 줄과 `requirements-trace.json`의 설명이 모두 `post_validate_r7`을 명시. `R7-POST-02` 시험이 등록 설명·로그·실제 검사 대상 3자 일치를 검증.

---

## 2. 기존 221개 시험 ID 보존 및 기대값 명시 갱신 내역

기존 ID는 하나도 폐기하지 않았고, R7 의미 변경에 따라 아래 시험의 **기대값·설명을 투명하게 갱신**했다(동일 ID 유지, 변경 사유 명시):

| ID | R6 기대값 | R7 기대값 |
|---|---|---|
| `OUT-11` | `PRESERVED_OBJECT_IDENTITY_MISMATCH`, removed=False | fail-safe: `PRESERVED_UNCERTAIN` / `DELETE_NOT_ATTEMPTED`, `preservation_observation=PATH_HOLDS_OTHER_OBJECT`, 외부 객체·이동된 자기 객체 모두 보존 |
| `OUT-12` | dev/ino 일치 시 자기 객체 unlink(`REMOVED_OWN_CREATED_OBJECT`) | **자동 삭제 포기**: 신원 확정이어도 unlink 안 함 — `PRESERVED_UNCERTAIN`, 경로에 보존, fd closed |
| `OUT-13` | `PRESERVED_*` outcome 코드 | 읽기전용 관찰 사유 기록(`OPENED_IDENTITY_UNAVAILABLE` / `PATH_NOW_SYMLINK` / `PATH_NOT_REGULAR_FILE`), 삭제 미시도 |
| `OUT-14` | R6: 레지스트리 기록 필수 | R7: **활성 앵커** 소유권 레지스트리 기록 필수(호출자 신원·호출자 작업단위 주장 모두 무권한) |
| `OUT-15` | R4+R5 보호 + R6 정책 | R4+R5+**R6** 보호(R6 SHA 34/34, tmp 포함) + R7 앵커 정책·fail-safe 정책 상수 검증 |
| `R6-OWN-04` | 이전 작업단위 기록으로 생성 후 교체 거절 | **생성 단계에서 거절**(`WORK_UNIT_CLAIM_NOT_ACTIVE`, 파일 미생성) + 다른 작업단위 주장 교체 거절 |
| `R6-CLN-01` | dirfd 재검증→격리→unlinkat→자기 객체 제거 | 격리·unlink 없음; 자기 실패 산출물 보존(`PRESERVED_UNCERTAIN`/`DELETE_NOT_ATTEMPTED`), fd closed |
| `R6-CLN-02` | 격리 전 경쟁 교체 시 외부 객체 복원·보존 | 격리 rename 없음; 경로의 외부 객체 무접촉(`PATH_HOLDS_OTHER_OBJECT`), 이름 기반 삭제 없음 |
| `R6-CLN-03` | dirfd 불가/해제 실패 시 삭제 포기·복원 | dirfd 관찰 불가 시 `OBSERVATION_UNAVAILABLE` 기록·보존, 이름 기반 격리/삭제 헬퍼 부재 확인 |
| `OUT-09` 설명 | `post_validate_r5 exclusive write` | `post_validate_r7 exclusive write` (REB7-OBS-02) |
| `OUT-01`·`TR-04`·`POST-01`·`POST-05` 설명 | R6 / 765 | R7 / **800** / 238 기준 |
| `TR-04`·`DEP-02`·`DEP-03` | `r6_*` 매니페스트 키 | `r7_execution_dependency_set` 키 + R6/R7 관계 필드 |
| `POST-01`·`POST-05`·`RE05`·`RI-02`·`RI-09` | 총수 221 | **238** (R7 신규 17 포함) |

`OUT-14`·`R6-OWN-01~03`·`R6-OWN-05`·`R6-FA-01~05`·`R6-REC-01~03`·`R6-SEQ-01`·`FT-13~15` 등 나머지 기존 시험은 무수정으로 통과했다.

---

## 3. 신규 R7 표적 시험 17건 (전건 PASS)

| ID | 검증 내용 |
|---|---|
| `R7-OWN-01` | 비활성 작업 단위 생성 권한 주장 거절(문자열 주장 R6·가짜 ID) + **같은 활성 ID 문자열의 비활성 앵커** 거절 + 활성 앵커 정상 생성 |
| `R7-OWN-02` | 비활성 작업 단위 교체 주장 거절(다른 ID 문자열 → `OTHER_WORK_UNIT`, 같은 ID 비활성 앵커 → `INACTIVE_ANCHOR`) + 활성 앵커 정상 교체 |
| `R7-OWN-03` | **등록값과 입력값 전부 일치해도 활성 권한 대체 불가**(같은 ID 문자열·dev/ino 일치하나 비활성 앵커 토큰 기록 → 거절; 미등록 파일에 활성 ID 문자열 주장 → UNCONFIRMED; fixture 경계가 R7 tmp 밖 거절) |
| `R7-OWN-04` | 정상 현행 작업 단위 생성·교체 회귀 + 교체 개방 후 실패 시 FD `finally` 종결·누수 0 + 이후 교체 가능 |
| `R7-CLN-01` | 삭제 일체성 미입증 시 보존·보고(`PRESERVED_UNCERTAIN`/`DELETE_NOT_ATTEMPTED`, 삭제 미시도, 독립 확인 요구) |
| `R7-CLN-02` | 격리 신원 미확정 시 자동 삭제 금지(경로 교체된 외부 객체 무접촉, 격리 파일 부재) |
| `R7-CLN-03` | 격리·복원 대상 충돌 보호(기존 객체·유사 격리명 객체 무접촉, 반복 정리 읽기전용) |
| `R7-CLN-04` | 삭제 호출 실패와 사후 확인 실패 구분(분류기 5상태) |
| `R7-CLN-05` | 링크 수 이상(nlink=2) 관측을 정상 제거로 승격하지 않음 |
| `R7-CLN-06` | 잔존 보고 완전성 및 FD 수명 정합성(누수 0, fd=None 정직 보고) |
| `R7-FA-01` | 기록 부재 + `confirmed=true` 모순 거절(평가기·파이프라인 `RECORD_ABSENT`) |
| `R7-FA-02` | `mismatch_reasons` 누락·형식 오류(6형태) 거절 — [] 정규화 없음, 원값 전파 |
| `R7-FA-03` | 비완료 상태·비정상 사유와 성공 플래그 모순 거절 |
| `R7-FA-04` | 확정 레코드 구조 오류·별도 조회 행 불일치·execution_id 불일치 거절 |
| `R7-FA-05` | 모든 비정상 반환에서 commit 보존·현재 수용 거절·재실행/승인 재사용 금지(파이프라인 + ledger recover) |
| `R7-POST-01` | 최종 800 관측이 마지막 합성 작업 이후임을 보장하는 순서 로직·스크립트 표지·finalize 사전 검사 검증 |
| `R7-POST-02` | OUT-09 등록 설명·로그·실제 검사 대상 3자 모두 `post_validate_r7` 일치 |

---

## 4. 교정 전 반례 재현 (`pre-fix-counterexamples-r7.json`) — 5/5

R6 기준선 35파일/2,059,765 B, `SHA256SUMS` 34/34 OK(aggregate `0e4c8e7f…debc4c` 일치), R5/R4/R3/R2/R1 핀 모두 일치. R6 원본 무수정(읽기 전용 import·열람만).

| ID | R6 재현 관측 |
|---|---|
| `REB7-N01` (High) | R6 가드가 호출자 주장 `work_unit_id="IAAS-REAL-EXECUTION-BRIDGE-01-R5"`로 생성 승인·기록, 같은 주장으로 교체 승인(내용 변경), 레지스트리에 `activation_token` 없음, 내부 활성 앵커 없음 |
| `REB7-N02` (High) | 격리 fd 검증 후 이름 기반 unlink 직전 qname을 외부 객체로 바꾸면 R6가 **외부 객체를 이름으로 삭제**하고도 `removed=True`·`residual_preserved=False` 보고(`POST_UNLINK_LINK_COUNT_UNCHANGED`), 자기 객체는 이동된 이름으로 잔존 |
| `REB7-N03` (Medium) | R6 평가기가 record_present=False·비완료 상태·비정상 사유·깨진 record 구조 모두 `verified=True`, 비-list `mismatch_reasons`를 []로 정규화하여 `verified=True`; R6 `recover()`가 모순 상태에 `completion_accepted=True` 반환 |
| `REB7-OBS-01` (Low) | R6 `post-validation.json` 19:13:15 종료 후 합성 trial(19:13:16)·반례(19:13:19)·보고서(19:14:57)·final-validation(19:15:13)·SHA256SUMS(19:15:21) 등 6건이 더 늦게 완료 |
| `REB7-OBS-02` (Low) | R6 OUT-09 등록 설명·test-log L187에 `post_validate_r5` 잔존, 실제 검사 대상은 `post_validate_r6.py` |

---

## 5. 합성 회귀 238/238

- `test-results.json`: `total=238`, `passed=238`, `failed=0`, `all_pass=true`, `preserved_221_ids_preserved=true`, `r7_new_tests_total=17`, `r6_new_tests_total=17`, 시험 구간 `2026-12-30T21:11:08~21:11:54 KST`.
- `trace-consistency-check.json`: `all_consistent=true`, `preserved_221_ids_present=true`, `r7_new_ids_present=true`, `required_requirement_keys_present=true`, `result_failed_ids=[]`.
- 카운터 출처 4분류 유지: `original_chmod_count=0`, `network_calls=0`, `synthetic_temp_root_cleanup_remaining=0`, 실승인·실실행·PRE-A 실측·L3 = `CODE_PATH_BLOCKED`.

---

## 6. 보존 대조 (800엔트리 / 37,826,400 B, 0/0/0) 및 REB7-OBS-01 최종 관측

- **시험 구간 대조** `preservation-comparison.json`: before `21:06:42` → after `21:12:00 KST`(318초), 800엔트리, changed/missing/added `0/0/0`, 기존 598/R1 28/R2 32/R3 35/R4 35/R5 37/**R6 35** 각각 동일, 이전 765·728·693 합계도 동일.
- **최종 관측** `post-validation.json`(`FINAL_800_POST_VALIDATION`, `REB7-OBS-01`): 모든 R7 산출물(합성 trial·pre-fix 반례·시험 결과·의존성 매니페스트·보고서·`final-validation.json`) 생성 완료 **이후 마지막 단계**에서 800엔트리 전수 재해시 → `all_identical=true`, `total_changed/missing/added=0/0/0`, `after_total_800={800, 37,826,400}`, `observation_started_after_last_other_artifact=true`. 관측 후 생성 파일은 `SHA256SUMS.txt`(체크섬 매니페스트)뿐임을 기록.
- `final-validation.json`: `all_valid=true`, `issues=[]`, `r6_baseline` 34/34·35파일, `r5` 36/36·37, `r4` 34/34·35, `r3` 34/34·35, `r2` 31/31·32, `r1` 27/27·28, `original_bridge01` 20/20·21 — 전 세대 SHA256SUMS 전수 일치. `final_post_validation_step.pending_after_this_file=true`(OBS-01 순서).

---

## 7. 합성 통합 파이프라인 trial (`synthetic-pipeline-trial.json`)

- `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `synthetic_evidence.final_trust_verdict=PASS`.
- 상태 8단계, 영속 사건 11개(`EXECUTION_COMPLETED` 뒤 `FINAL_ACCEPTANCE_CONFIRMED`), 완료 전 검증 `confirmed=true`.
- `final_acceptance_confirmed=true`, `final_acceptance_transaction_committed=true`, `final_acceptance_post_commit_reread_verified=true`, `final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_content_verified=true`.
- R7 의미 평가: `final_acceptance_post_read_evaluation.verified=true`, `failures=[]`, `mismatch_reasons_is_list=true`, `separate_record_consistent=true`, `record_valid=true`, `execution_state_ok=true`; `final_acceptance_post_state.confirmed=true`, 4검사 전부 true.
- `synthetic_only=true`, `real_execution=false`, `approval_issued=false`.

## 8. 의존성 매니페스트 (`execution-input-manifest.json`)

- R7 실행 의존 집합: AST import closure 9 + 명시 비-AST 3 = **12파일 / 506,753 B**, self-verification `ok=true`, issues `[]`.
- R6 → R7 동일 집합(AST 9 + 명시 3 = 12) 관계 기계 매핑, `r7_correction_tool_set`(검증·교정 도구 8파일, `TOOL_NOT_EXECUTION_INPUT`).

---

## 9. 산출물 목록 (`/workspace/downloads/iaas-real-execution-bridge-01-r7/`, 35파일)

- 보고/검증: `00-BRIDGE-01-R7-REPORT.md`, `final-validation.json`, `post-validation.json`, `execution-input-manifest.json`, `preservation-before.json`, `preservation-after.json`, `preservation-comparison.json`, `pre-fix-counterexamples-r7.json`, `synthetic-pipeline-trial.json`, `test-results.json`, `test-log.txt`, `requirements-trace.json`, `trace-consistency-check.json`, `SHA256SUMS.txt`
- 모듈: `bridge_approval.py`, `bridge_boundary.py`, `bridge_command_pins.py`, `bridge_dependency_manifest.py`, `bridge_evidence.py`, `bridge_ledger.py`, `bridge_manifest_verify.py`, `bridge_output_guard.py`, `bridge_phase_evidence.py`, `bridge_pipeline.py`, `bridge_precheck_guard.py`, `bridge_supervisor.py`, `bridge_test_child.py`
- 스크립트: `build_execution_dependency_manifest.py`, `capture_r7_preservation_snapshot.py`, `compare_r7_preservation.py`, `emit_synthetic_trial_artifact.py`, `finalize_r7_validation.py`, `post_validate_r7.py`, `reproduce_r7_prefix_counterexamples.py`, `run_bridge_r7_tests.py`

---

## 10. 한계·미확인 사항

- 본 작업은 합성·정적 검증 범위다. 실제 HK 승인 채널·외부 실행자·영속 원장 위치·L3 실측은 미확정이며, `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=False`, `PRE_A=NOT_RUN`, `EXECUTION=BLOCKED`, 실제 663건 `NOT_RUN`을 유지한다.
- `preservation` 대조는 전후 두 관측 시점의 파일별 SHA-256 동일성만 입증한다(연속 무변경 보증 아님, `proven_whole_period_no_change_warranty=false`).
- REB7-N02는 Astra 권고 대안 A를 채택해 **자동 삭제 자체를 포기**했다(R7 실행 준비 단계에서 불확실 삭제보다 원본 보존을 우선). `REMOVED_VERIFIED`는 분류기 계약으로만 존재하며 실패 정리 경로에서 호출되지 않는다.
- REB7-N01의 앵커는 프로세스-로컬 모듈 인스턴스 단위다(모듈 reload/새 프로세스에서 이전 소유권 기록 무효). 외부 호스트의 독립 재실행은 Astra 검토 단계 몫이다.
- `Pilot-017` 게시는 완료 보고 후 별도 게시 작업(승인에 따라)으로 진행한다.

---

## 회신 형식 (요청) — 맨 마지막 요약 JSON 블록

**기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라.**

구체적으로:

1. **본문 = 상세 기술 검토 보고서**: 회신 첫머리부터 사람이 읽는 상세 보고서를 작성해 주세요. ① 전체 판정과 근거, ② 지적 5건(`REB7-N01`·`REB7-N02` High · `REB7-N03` Medium · `REB7-OBS-01`·`REB7-OBS-02` Low) 재판정 표(항목·판정·근거·확인 파일·행·수치), ③ R7-A~R7-D 트랙별 확인 결과, ④ 238개 시험(기존 221 + R7 신규 17 OWN/CLN/FA/POST) 재검증 결과(통과 확인·미흡 항목), ⑤ 교정 전 반례 5/5 재현 타당성 확인, ⑥ R7 합성 EX-08급 통합 파이프라인·RI-01~10 검토 결과, ⑦ 10개 핵심 검토 항목(`focus_reviews`)별 검토 결과, ⑧ 보존 800엔트리 `0/0/0`·관측 범위(시험 구간/모든 산출물 후 마지막 `FINAL_800_POST_VALIDATION` 관측)·08:49 KST 사고 기록 보존 및 R3/R4/R5/R6/R7 신규 사고 0건·R3 시작 시각 정오표(13:01:15→13:01:11 KST)·R4 N06 계측 필드 정오표 유지·종료 코드 계약·기대값 재검토 명시·REB7-N02 대안 A fail-safe(자동 삭제 포기·보존) 확인·경계(`d03_isolated`, `/workspace/dart` 무변경, 실제 663건 `NOT_RUN`, `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=False`, `PRE_A=NOT_RUN`, `EXECUTION=BLOCKED`) 확인, ⑨ 원문 코드·JSON 대조 근거(파일:행 인용), ⑩ 잔여·신규 결함 목록(ID·심각도·요약·근거), ⑪ 미확인·경계 표기 검토, ⑫ 권고 조치를 **생략·요약 없이 전부** 적어 주세요. 표·근거 인용·판정 이유를 빠뜨리지 말아 주세요.
2. **맨 마지막 = 기계 검증용 요약 JSON 블록 하나**: 상세 보고서 본문이 끝난 뒤, 문서의 **맨 마지막**에 ```` ```json ... ``` ```` 코드 블록 **하나**를 두고 그 안에 아래 형식의 JSON 객체 **하나**를 넣어 주세요. 이 블록이 Pickle 수신 검증기의 파싱 대상입니다.

요약 JSON 필수 필드 (`IAAS-ASTRA-REPLY-V1`):

- `transport_version`: `"IAAS-ASTRA-REPLY-V1"`
- `case_id`: `"IAAS-BRIDGE-01-R7-PILOT-017"`
- `pilot_id`: `"IAAS-BRIDGE-01-R7-PILOT-017"`
- `work_unit`: `"IAAS-REAL-EXECUTION-BRIDGE-01-R7"`
- `in_reply_to`: `"IAAS-REAL-EXECUTION-BRIDGE-01"`
- `reply_to_message_id`: `"MSG-df12916b1d742dba2aa828eeeb77c92d"` (`00-CASE-MANIFEST.json`의 `message_id` 값)
- `round`: `8` (BRIDGE-01 스레드 — Handover v14.6 `FAIL` 이후 R7 재검토 라운드)
- `auditor`: `"ASTRA"`
- `manifest_sha256`: `00-CASE-MANIFEST.json` **파일 바이트 그대로**의 SHA-256 (64자리 소문자 hex)
- `verdict`: `"PASS"`(R7 교정이 요구를 충족·결함 해소) / `"FAIL"`(미흡·결함 잔존) / `"BLOCK"`(파일을 읽지 못함 — GitHub 본문 접근 차단 시)
- `rationale`: 전체 판정 이유 1문장 이상
- `finding_reassessment`: **5개 항목** 배열 — `REB7-N01`, `REB7-N02`, `REB7-N03`, `REB7-OBS-01`, `REB7-OBS-02`. 각 원소: `{"id": "REB7-N01", "verdict": "CLOSED|PARTIAL|OPEN|NOT_VERIFIED", "summary": "재판정 요약", "evidence_ref": "확인한 파일·행·수치"}`
- `test_verification`: 객체 하나 — `{"total": 238, "verified_pass": <int>, "verified_fail": <int>, "failed_test_ids": [<실패 시험 id>], "preserved_221_ids_preserved": <bool>, "summary": "...", "evidence_ref": "..."}` (238 시험 재검증 집계)
- `pre_fix_repro_verification`: 객체 하나 — `{"total": 5, "verified_reproduced": <int>, "failed_repro_ids": [<재현 안 된 id>], "summary": "...", "evidence_ref": "..."}` (교정 전 반례 5건 재현 확인)
- `focus_reviews`: 객체 하나에 아래 **10개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}` — 키: `active_work_unit_anchor_review`, `cleanup_preserve_failsafe_policy_review`, `post_read_semantic_evaluation_contract_review`, `late_final_observation_order_review`, `out09_naming_consistency_review`, `expectation_revision_transparency_review`, `prior_invariant_retention_review`, `synthetic_pipeline_r7_review`, `preservation_800_and_incident_record_review`, `regression_and_trace_consistency_review`
- `artifacts_verified`: 읽고 확인한 파일의 `{"artifact_id", "sha256"}` 목록 — 값은 `00-CASE-MANIFEST.json`의 `files[]` 사용(예: `REQUEST` = 이 문서, `bridge-01-r7/00-BRIDGE-01-R7-REPORT.md`, `bridge-01-r7/test-results.json`, `bridge-01-r7/bridge_output_guard.py`, `bridge-01-r7/bridge_ledger.py`, `bridge-01-r7/bridge_pipeline.py`, `bridge-01-r7/bridge_boundary.py`, `bridge-01-r7/bridge_dependency_manifest.py`, `bridge-01-r7/execution-input-manifest.json`, `bridge-01-r7/pre-fix-counterexamples-r7.json`, `bridge-01-r7/synthetic-pipeline-trial.json`, `bridge-01-r7/preservation-comparison.json`, `bridge-01-r7/post-validation.json` 등). 최소한 `REQUEST`와 `bridge-01-r7/00-BRIDGE-01-R7-REPORT.md`를 포함해 주세요.
- `findings`: 발견 사항 배열 (없으면 `[]`). 각 원소: `{"id", "severity": "Critical|High|Medium|Low|Info", "summary", "evidence_ref"(선택)}`
- `additional_material_requests`: 추가 자료 요청 배열 (없으면 `[]`). 각 원소: `{"request_id", "paths", "reason"}`
- `approval_issued`: **항상 `false`** — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `issued_at_utc`: 회신 시각 UTC (예: `2026-12-30T12:30:00Z`)
- (권장, 선택) `track_review`(R7-A~R7-D), `recommended_disposition`, `verification_scope`, `preservation_review`, `handover` — 이전 회신과 같은 형식의 참고 블록

요약 JSON 골격(값은 직접 확인해서 채웁니다):

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-BRIDGE-01-R7-PILOT-017",
  "pilot_id": "IAAS-BRIDGE-01-R7-PILOT-017",
  "work_unit": "IAAS-REAL-EXECUTION-BRIDGE-01-R7",
  "in_reply_to": "IAAS-REAL-EXECUTION-BRIDGE-01",
  "reply_to_message_id": "MSG-df12916b1d742dba2aa828eeeb77c92d",
  "round": 8,
  "auditor": "ASTRA",
  "manifest_sha256": "<00-CASE-MANIFEST.json 바이트의 SHA-256>",
  "verdict": "PASS",
  "rationale": "...",
  "finding_reassessment": [
    {"id": "REB7-N01", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB7-N02", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB7-N03", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB7-OBS-01", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB7-OBS-02", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."}
  ],
  "test_verification": {
    "total": 238,
    "verified_pass": 238,
    "verified_fail": 0,
    "failed_test_ids": [],
    "preserved_221_ids_preserved": true,
    "summary": "...",
    "evidence_ref": "..."
  },
  "pre_fix_repro_verification": {
    "total": 5,
    "verified_reproduced": 5,
    "failed_repro_ids": [],
    "summary": "...",
    "evidence_ref": "..."
  },
  "focus_reviews": {
    "active_work_unit_anchor_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "cleanup_preserve_failsafe_policy_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "post_read_semantic_evaluation_contract_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "late_final_observation_order_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "out09_naming_consistency_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "expectation_revision_transparency_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "prior_invariant_retention_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "synthetic_pipeline_r7_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "preservation_800_and_incident_record_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "regression_and_trace_consistency_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  },
  "artifacts_verified": [
    {"artifact_id": "REQUEST", "sha256": "<01-REVIEW-REQUEST.md의 sha256>"},
    {"artifact_id": "bridge-01-r7/00-BRIDGE-01-R7-REPORT.md", "sha256": "<해당 파일 sha256>"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2026-12-30T12:30:00Z"
}
```

> GitHub 본문 접근이 차단되어(`verdict: "BLOCK"`) HK의 단일 원문 번들(`all38.zip` 등) 병행 전달분으로 검토를 진행한 경우에도 같은 형식으로 회신해 주시고, `rationale`에 어떤 경로로 파일을 수신했는지 적어 주세요.
