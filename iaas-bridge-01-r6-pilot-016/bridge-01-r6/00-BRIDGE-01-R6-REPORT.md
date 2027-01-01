# IAAS-REAL-EXECUTION-BRIDGE-01-R6 보고서 — REB6-N01~N04·OBS-01 제한 교정, 합성 회귀 221/221, 보존 765 0/0/0

| 구분 | 내용 |
|---|---|
| 문서 성격 | 오프라인 제한 교정·합성 검증 보고서 — 실제 실행 승인·승인 레코드·환경 지정서가 **아니다** |
| 작업 단위 | `IAAS-REAL-EXECUTION-BRIDGE-01-R6` (Astra Handover v14.5 / `PILOT-015` Round 6 `FAIL — TARGETED R6 CORRECTION REQUIRED` 반영, 기존 원본·R1~R5 무변경, 실제 실행 0회) |
| 검토 입력 | `/workspace/iaas-interop/inbox/IAAS-BRIDGE-01-R5-PILOT-015-R6/reply-raw.txt` (2,735행, sha256 `6a1a82eb5fa8740ae5554cafe4fcff6082a0404752d9b555cb474bc1622ce631`, 2026-12-30 18:32:28 KST 기준) |
| 기준선(수정 금지) | R5 `/workspace/downloads/iaas-real-execution-bridge-01-r5/` 37파일/1,908,761 B — `SHA256SUMS.txt` **36/36 OK** (sha256 `69b56259…d7dd`) · R4 35파일 34/34 · R3 35파일 34/34 · R2 32파일 31/31 · R1 28파일 27/27 · 원본 bridge-01 21파일 20/20 |
| 신규 출력 | `/workspace/downloads/iaas-real-execution-bridge-01-r6/` (임시 `/workspace/.tmp/iaas_bridge_01_r6/` — 시험·시험 후 삭제, 잔존 0) |
| 보호 대상 | 관리상 합계 **765엔트리 / 35,766,635 B** (기존 728 = 598 + R1 28 + R2 32 + R3 35 + R4 35, + R5 37) 전후 대조 **changed/missing/added = 0/0/0** (시험 구간 + 별도 사후) |
| 경계 | 실제 HK 승인 레코드 발급 **0** · 실제 제품 663건 실행 **0** · 실제 `PRE-A` 실측 **0** · `L3` 적용 **0** · 원본 `chmod` **0** · 네트워크/SSH/GitHub push/Actions/운영/D-03 접촉 **0** · 추가 비용 **$0** |
| 상태 유지 | `approval_issued=false` · `REAL_EXECUTION_LAYER_READY=False` · `PRE_A=NOT_RUN` · `EXECUTION=BLOCKED` · `D-03` 완전 분리 |

---

## 0. 핵심 결과

| 항목 | 결과 |
|---|---|
| 기존 204개 시험 ID 보존·통과 | **204/204 PASS** (레거시 66 + R1 36 + R2 28 + R3 34 + R4 26 + R5 14 — ID 전원 유지) |
| R6 신규 표적 시험 | **17/17 PASS** — `R6-OWN-01~05`(5) · `R6-CLN-01~03`(3) · `R6-FA-01~05`(5) · `R6-REC-01~03`(3) · `R6-SEQ-01`(1) |
| 전체 합성 시험 | **221/221 PASS / 0 FAIL** (`test-results.json`, `test-log.txt`, `trace-consistency-check.json` `all_consistent=true`) — 시험 구간 19:12:11~19:13:01 KST |
| 교정 전 반례 재현(pre-fix) | **5/5 재현** (`pre-fix-counterexamples-r6.json`, 19:13:2x KST) — 형식 결함 4건(`REB6-N01`·`N02`·`N03`·`N04`) + 비차단 관찰 1건(`REB6-OBS-01`), R5 폴더 읽기 전용 import/열람, R5 36/36·R4 34/34·R3 34/34·R2 31/31·R1 27/27 해시 일치 |
| 보존 전후 대조(시험 구간) | **765엔트리 / 35,766,635 B** `0/0/0` — before 19:09:14 → after 19:13:11 KST (237초), 기존 693·728 및 R4 35·R5 37 각각 동일 (`preservation-comparison.json`) |
| 최종 사후 대조(별도 단계) | `post_validate_r6.py` → `post-validation.json` **765엔트리 `0/0/0`** (별도 시점 fresh 스냅샷, 전용 생성 `guarded_create_text` 경유, 시험 단계와 분리) |
| 합성 통합 파이프라인 | `synthetic-pipeline-trial.json` `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `pre_completion_verification.confirmed=true`(11/11), `final_acceptance_confirmed=true`, `final_acceptance_transaction_committed=true`, `final_acceptance_post_commit_reread_verified=true`, `final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_content_verified=true`, `final_acceptance_post_read_evaluation.verified=true`(checks 4/4), `final_acceptance_post_state.confirmed=true`, `ledger_events` 마지막 사건 `FINAL_ACCEPTANCE_CONFIRMED`(seq 11) |
| 출력 루트 강제 가드 | `bridge_output_guard.py` — `--output-root` 필수, 보호 경로(R5 산출물·R5 임시 포함)·비허용·심볼릭 이탈·prefix 혼동·traversal 시 **rc 78**, 인자 누락 시 **rc 2**, 신규 산출물 `O_EXCL + 파일 객체 정합` 전용 생성, 실패 정리 **dirfd `O_DIRECTORY|O_NOFOLLOW` 고정 → O_NOFOLLOW 재오픈 신원 대조 → 같은 dirfd 격리 후 fd 재검증 → unlinkat(dir_fd)**, 불확실 시 **삭제 포기·잔존 보존 보고**, 교체는 **가드 작업 단위 소유권 레지스트리 `(path, dev, ino, work_unit_id)` 일치 시에만 허용** |
| 의존성 매니페스트 | `execution-input-manifest.json` — R6 AST closure **9** + 명시 비-AST **3** = 관리 **12파일 / 478,152 B**, CB-FINAL 3집합 분리 유지, self-verification `ok=true` |

---

## 1. Round 6 지적 대응표 (`R6-A~C`)

| 지적 | 심각도 | 트랙 | 교정 위치 | 신규 시험 |
|---|---|---|---|---|
| **REB6-N01** (REB5-N02 잔여) | **High** | R6-A | `bridge_output_guard.py` — `_OWNED_FILE_IDENTITIES` 작업 단위 레지스트리 `(path, dev, ino, work_unit_id)` 생성 시 기록, `guarded_replace_text`는 레지스트리 일치 시에만 허용. 호출자 `owned_identity`는 **소유권 근거에서 제외**(보조 기대값 전용, 불일치 시 거부). 다른/이전 작업 단위 기록은 `WRITE_REPLACE_OWNERSHIP_OTHER_WORK_UNIT`, 레지스트리 없음은 `WRITE_REPLACE_OWNERSHIP_UNCONFIRMED`, 신원 불일치는 `WRITE_REPLACE_OWNERSHIP_MISMATCH` | R6-OWN-01~05 |
| **REB6-N02** (REB5-N02 잔여) | Medium | R6-A | `bridge_output_guard.py` — `_open_parent_dirfd`(O_DIRECTORY|O_NOFOLLOW), `_cleanup_created_file`: dirfd 기준 `lstat` → `O_NOFOLLOW` 재오픈 fd의 `fstat` 신원 대조 → 같은 dirfd 내 고유 격리명으로 `renameat` → 격리 항목을 `O_NOFOLLOW` 재오픈·fd 신원 재검증 → 검증된 항목만 `unlinkat(dir_fd)` 및 fd link-count 감소 확인. 격리 후 신원 불일치 시 원경로로 복원 후 보존·보고, dirfd/재검증/격리/해제 불가 시 삭제 포기·잔존 보존 | R6-CLN-01~03 |
| **REB6-N03** (REB5-OBS-01 잔여) | **High** | R6-B | `bridge_pipeline.py` — `evaluate_final_acceptance_post_state`: `confirmed==true` + `checks` 4항목 전건 `true` + `mismatch_reasons` 공백일 때만 `verified`. 사후 재조회가 예외 없이 반환되어도 미충족이면 `POST_COMMIT_REREAD_MISMATCH`(또는 `POST_COMMIT_REREAD_RECORD_ABSENT`)로 명시하고 `final_acceptance_post_commit_reread_verified=false`, `final_acceptance_content_verified=false`, `final_acceptance_confirmed=false`(현재 감사 수용 미승격), commit 사실(`final_acceptance_transaction_committed=true`)은 보존. 조회 예외는 `POST_COMMIT_REREAD_UNCONFIRMED` | R6-FA-01~05 |
| **REB6-N04** (REB5-OBS-01 잔여) | Medium | R6-B | `bridge_ledger.py` — `recover()`가 `final_acceptance_state()`의 실제 반환을 그대로 전파: 기록 부재는 `record_present=false`·`reason_code=FINAL_ACCEPTANCE_CONFIRMED_RECORD_ABSENT`·`reason_class=RECORD_ABSENT`, 기록 존재+내용 불일치는 `record_present=true`·`reason_code=FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH`·`reason_class=RECORD_CONTENT_MISMATCH`·`final_acceptance_mismatch_reasons`·`final_acceptance_checks`·`operator_followup`. 두 상태 모두 완료 수용 거부·자동 재실행 금지·승인 재사용 금지 유지, 후속 조치 클래스 분리 | R6-REC-01~03 |
| **REB6-OBS-01** (비차단 Low) | Low | R6-C | `bridge_phase_evidence.STAGE_TIME_RELATION_CONTRACT`·`bridge_approval.tie_break_policy`에 `canonical_event_sequence_source=VERIFIED_STAGE_EVENTS_ARRAY_POSITION`, `explicit_seq_field_policy=OPTIONAL_AUXILIARY_IF_PRESENT_MUST_EQUAL_ARRAY_POSITION`, `explicit_seq_field_required=false`, `tie_break_sequence_definition` 명시. `verify_chain`은 명시 `seq`가 있으면 **정수·배열 위치 일치**를 검사(불일치 시 체인 거부), 동률 증명은 검증된 배열 위치(0-기반)를 정식 순번으로 사용하고 증명 레코드에 `sequence_source`·명시 필드 존재/값 기록 | R6-SEQ-01 |

---

## 2. 지적별 교정 상세

### 2.1 REB6-N01 (High) — 객체 식별과 작업 소유권 분리(R6-A)

- **교정 전 R5 동작**(`pre-fix-counterexamples-r6.json` `REB6-N01`, 실행 관측): 가드 생성 기록이 없는 일반 파일에 호출자가 현재 파일의 `(dev, ino)`와 같은 `owned_identity`를 넘기면 R5 `guarded_replace_text`가 이를 소유권 근거로 인정(`CALLER_SUPPLIED_OWNED_IDENTITY`)해 내용을 `TOK1`→`TOK2`로 실제 교체했다. `r5_guard_has_work_unit_registry=false`.
- **R6 교정**:
  - 가드 독립 레지스트리 `_OWNED_FILE_IDENTITIES`의 각 항목은 **배타 생성 성공 직후에만** 기록: `path`(정규 realpath), `dev`, `ino`, `work_unit_id`(기본 `IAAS-REAL-EXECUTION-BRIDGE-01-R6`, 호출 인자로 명시 가능), `recorded_epoch`, `source=GUARD_EXCLUSIVE_CREATE_WORK_UNIT_REGISTRY`.
  - `guarded_replace_text`는 레지스트리 항목이 **없으면** `WRITE_REPLACE_OWNERSHIP_UNCONFIRMED`, 항목의 `work_unit_id`가 현재 작업 단위와 다르면 `WRITE_REPLACE_OWNERSHIP_OTHER_WORK_UNIT`, 항목/현재 객체 `(dev,ino)` 불일치는 `WRITE_REPLACE_OWNERSHIP_MISMATCH`로 **open/ftruncate 전에** 거부. open 후 `verify_open_file_object`와 소유 신원을 다시 대조(`WRITE_REPLACE_OWNERSHIP_MISMATCH_AFTER_OPEN`).
  - 호출자 `owned_identity`는 **소유권 증명에서 완전히 제외**했다. 레지스트리 일치 후 전달된 경우에만 보조 기대값으로 대조하며 불일치 시 `WRITE_REPLACE_OWNERSHIP_MISMATCH`. 반환 필드 `caller_identity_role=AUXILIARY_ONLY_NOT_OWNERSHIP`, `ownership_source=GUARD_WORK_UNIT_OWNERSHIP_REGISTRY`, `ownership_registry_record` 포함.
  - 정책 상수 `REPLACE_OWNERSHIP_POLICY`: `ownership_registry_key=(path, dev, ino, work_unit_id)`, `caller_supplied_identity=NEVER_OWNERSHIP_EVIDENCE; AUXILIARY_EXPECTATION_ONLY`.
- **기존 OUT-14 기대값 명시 재검토**: R5 OUT-14의 `caller_identity_allowed`(일치 식별값 토큰으로 교체 허용) 긍정 기대는 **R6에서 `caller_identity_alone_refused`(동일 식별값 토큰만으로는 `WRITE_REPLACE_OWNERSHIP_UNCONFIRMED` 거부)** 로 변경했다. 같은 시험 ID `OUT-14`를 유지하고 설명·상세 키에 R6 변경을 명시했다. 이는 계약 강화에 따른 의도적 기대값 갱신이며 시험 삭제·ID 제거가 아니다.

### 2.2 REB6-N02 (Medium) — 실패 정리 비교↔삭제 일체성(R6-A)

- **교정 전 R5 동작**(`pre-fix-counterexamples-r6.json` `REB6-N02`, 실행 관측): R5 정리 함수는 fd를 먼저 닫고 `lstat(path)`로 신원 일치를 본 뒤 별도 `os.unlink(path)`를 호출했다. lstat 뒤 unlink 전 사이에 경로가 다른 객체로 바뀌면 R5는 그 **다른 객체를 삭제**하고 `REMOVED_OWN_CREATED_OBJECT`·`residual_preserved=false`로 보고했다(관측: `r5_foreign_object_still_present_after_cleanup=false`). dirfd/quarantine 미사용.
- **R6 교정**:
  - `_open_parent_dirfd(parent)`: `O_RDONLY|O_DIRECTORY|O_NOFOLLOW`로 부모 디렉터리 객체를 고정.
  - `_cleanup_created_file`: ① dirfd 기준 `os.stat(name, dir_fd=dirfd, follow_symlinks=False)`로 심볼릭/비정규/신원 확인 → ② `os.open(name, O_RDONLY|O_NOFOLLOW, dir_fd=dirfd)`로 재오픈한 fd의 `fstat` 신원을 생성 신원과 대조(`recheck_opened_fd_verified`) → ③ 같은 dirfd 안에서 고유 격리명(`.iaas-r6-cleanup-<pid>-<rand>.tmp`)으로 `os.rename(..., src_dir_fd=dirfd, dst_dir_fd=dirfd)` → ④ 격리명을 `O_NOFOLLOW`로 재오픈해 fd를 다시 대조(`quarantine_fd_verified`) → ⑤ 일치할 때만 `os.unlink(qname, dir_fd=dirfd)`(unlinkat) 후 보유 fd의 `st_nlink`가 감소했는지와 원경로 부재 확인.
  - 격리 후 신원이 다르면(경쟁 교체) **삭제하지 않고 원경로로 복원**하고 `PRESERVED_OBJECT_IDENTITY_MISMATCH_AT_QUARANTINE`·`quarantine_restored=true`·`removed=false`·`residual_preserved=true` 보고. dirfd 열기 실패·재검증 실패·격리 실패·unlinkat 실패 시 모두 삭제를 포기하고 잔존을 보존·보고(원경로 복원 시도 포함).
  - 정책 상수 `FILE_OBJECT_CLEANUP_POLICY`: `unlink_mechanism=DIRFD_O_NOFOLLOW_RECHECK + SAME_DIRFD_QUARANTINE_FD_VERIFY + UNLINKAT_DIR_FD`, `dirfd_or_recheck_unavailable=PRESERVE_AND_REPORT_RESIDUAL`, `residue_zero_prioritized_over_safety=false`.
- **기존 OUT-11~13**: 의미 유지(타 객체 보존·자기 객체 정리·불확실 보존). OUT-12 정상 자기 객체 정리는 새 메커니즘으로 통과하며 `cleanup_mechanism`·`dirfd_opened`·`quarantine_fd_verified` 필드가 추가로 기록된다.

### 2.3 REB6-N03 (High) — 사후 조회 성공과 내용 검증 성공 분리(R6-B)

- **교정 전 R5 동작**(`pre-fix-counterexamples-r6.json` `REB6-N03`, 실행 관측): R5 파이프라인에 사후 재조회 `final_acceptance_state`가 예외 없이 `confirmed=false`+`FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH`를 반환하도록 주입했더니(읽기 성공), R5는 `POST_COMMIT_REREAD_VERIFIED=true`, `final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_confirmed=true`를 반환했다.
- **R6 교정**:
  - 순수 평가 함수 `evaluate_final_acceptance_post_state(post_fa_state)` 추가: `verified = confirmed is True AND checks가 비어있지 않고 전건 True AND 필수 4검사 존재 AND mismatch_reasons 공백`. 결과에 `checks_failed`·`checks_missing`·`record_present`·`reason`·`mismatch_reasons` 보존.
  - 파이프라인 사후 블록(9e)에서 `post_dump` 재조회 성공 여부와 무관하게 위 평가를 적용:
    - 통과 + 사건·확정행 존재 → `POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_post_commit_reread_verified=true`, `final_acceptance_content_verified=true`, `final_acceptance_confirmed=true`.
    - 조회 성공·내용 불일치/검사 실패 → `POST_COMMIT_REREAD_MISMATCH`(기록 부재면 `POST_COMMIT_REREAD_RECORD_ABSENT`), `final_acceptance_post_commit_reread_verified=false`, `final_acceptance_content_verified=false`, `final_acceptance_confirmed=false`, `final_acceptance_requires_independent_reverification=true`, `blocking_reasons=[FINAL_ACCEPTANCE_POST_COMMIT_REREAD_CONTENT_MISMATCH]`; `final_acceptance_transaction_committed=true`(commit 사실) 및 `final_acceptance_confirmation_recorded=true`는 보존.
    - 조회 예외 → `POST_COMMIT_REREAD_UNCONFIRMED`, commit 보존, `final_acceptance_confirmed=false`(현재 감사 수용 미승격; 독립 재조회 없는 성공 표시 금지).
  - 파이프라인 `final_acceptance_post_state`·`final_acceptance_post_reason`·`final_acceptance_mismatch_reasons`·`final_acceptance_post_read_evaluation`로 원장의 실제 반환 사유·검사 상세를 그대로 전달.
  - 테스트 전용 fault 2종 추가: `FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_STATE_MISMATCH`(정상 반환+confirmed=false+사유), `FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_CHECKS_FALSE`(confirmed=true이나 검사 하나 false).
- **기존 FT-14 기대값 명시 재검토**: ① 사후 조회 예외 케이스의 `final_acceptance_confirmed` 기대를 R5의 `true`에서 R6 **`false`** 로 변경(commit·기록 생성은 true 보존, 현재 수용은 미승격; 새 연결의 독립 재조회는 정상 기록을 확인해 `ALREADY_COMPLETED_REFUSE_RERUN` 유지). ② `final_acceptance_content_verified=false`·`final_acceptance_requires_independent_reverification=true`·`auto_rerun_allowed=false`·`approval_reuse_allowed=false` 확인 추가. ③ 같은 ID에 사후 조회 성공+내용 불일치(confirmed=false)와 검사 실패(confirmed=true, check false) 하위 사례를 추가했다. 시험 ID는 유지했다.
- **FT-13 보강**: 변조 확정 행의 `recover()` 결과가 `final_acceptance_record_present=true`, `reason_code=FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH`, `final_acceptance_mismatch_reasons`·`final_acceptance_checks`를 `final_acceptance_state`와 동일하게 전달하는지 추가 확인.

### 2.4 REB6-N04 (Medium) — 회복 결과의 기록 부재 vs 내용 불일치 전파(R6-B)

- **교정 전 R5 동작**(`pre-fix-counterexamples-r6.json` `REB6-N04`, 실행 관측): 샌드박스 원장의 확정 행 봉인 해시를 변조하면 R5 `final_acceptance_state`는 `confirmed=false`, `record_present=true`, `FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH`를 반환했지만, R5 `recover()`는 `final_acceptance_record_present=false`, `reason_code=FINAL_ACCEPTANCE_CONFIRMED_RECORD_ABSENT`로 반환했다.
- **R6 교정**: `recover()`의 `COMPLETED` 분기에서 `final_acceptance_state()` 반환을 그대로 사용한다.
  - 기록 부재: 기존 action `COMPLETED_FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION`, `final_acceptance_record_present=false`, `reason_code=FINAL_ACCEPTANCE_CONFIRMED_RECORD_ABSENT`, `reason_class=RECORD_ABSENT`, `operator_followup=INDEPENDENT_RECORD_ABSENCE_CONFIRMATION_REQUIRED`, `mismatch_reasons=[]`.
  - 기록 존재·내용 불일치: action `COMPLETED_FINAL_ACCEPTANCE_CONTENT_MISMATCH_REQUIRES_INDEPENDENT_REVERIFICATION`, `final_acceptance_record_present=true`, `final_acceptance_record_present_observed=true`, `final_acceptance_state_reason`, `final_acceptance_mismatch_reasons`(원장 실제 목록), `final_acceptance_checks`(원장 실제 검사), `final_acceptance_record`, `reason_code=FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH`, `reason_class=RECORD_CONTENT_MISMATCH`, `operator_followup=INDEPENDENT_LEDGER_CONTENT_INVESTIGATION_REQUIRED`.
  - 정상 확정: 기존 `ALREADY_COMPLETED_REFUSE_RERUN`·`completion_accepted=true` 유지(추가로 상태 사유·검사 필드 기록).
  - 두 비정상 상태 모두 `completion_accepted=false`, `final_acceptance_confirmed=false`, `auto_resume_allowed=false`, `auto_rerun_allowed=false`, `approval_reuse_allowed=false`, 독립 재검증 요구 유지.

### 2.5 REB6-OBS-01 (Low) — 사건 순번 계약 명료화(R6-C)

- 계약 문자열: `STAGE_TIME_RELATION_CONTRACT`와 `tie_break_policy`에 정식 순번을 **해시체인으로 검증된 `stage_events` 배열의 0-기반 위치**로 정의하고, 명시 `seq`는 **선택적 보조 필드**(존재 시 배열 위치와 정수 일치 필수, 불일치 시 체인 거부)로 명시했다. `tie_break_requires_event_seq=true`는 "정식 순번(배열 검증 위치) 필요"의 의미로 유지하고 `canonical_event_sequence_source`·`explicit_seq_field_policy`·`explicit_seq_field_required=false`를 추가했다.
- 구현: `verify_chain`이 `seq` 존재 시 타입(int, bool 제외)과 배열 위치 일치를 검사하고, 동률 순번 증명은 배열 위치를 사용하며 증명 항목에 `sequence_source`·`left_explicit_seq_field_present`·`left_explicit_seq` 등을 기록한다.
- 시험 `R6-SEQ-01`: 계약 필드 일치, 명시 `seq` 있는 동률 정상, **명시 `seq` 전부 제거해도 배열 위치로 동률 증명 성공**(`left_explicit_seq_field_present=false`, 위치 2<3, `sequence_source` 기록), `seq=9` 불일치 시 체인 거부(`STAGE_EVENT_SEQ_FIELD_MISMATCH`, `order_proven=false`) 확인.

---

## 3. 교정 전 반례 재현 5/5 (`pre-fix-counterexamples-r6.json`, 19:13:2x KST)

| ID | 심각도 | R5 기준선 재현 관측 | 증거 유형 |
|---|---|---|---|
| REB6-N01 | High | 가드 생성 기록 없는 기존 파일을 호출자 supplied `(dev,ino)` 토큰만으로 `TOK1`→`TOK2` 교체 성공, `ownership_source=CALLER_SUPPLIED_OWNED_IDENTITY`, 같은 inode 변경, R5 가드에 `work_unit_id` 레지스트리 없음 | 실행 관측(R5 가드 읽기 전용 import, R6 tmp 샌드박스) |
| REB6-N02 | Medium | R5 정리 `lstat` 일치 후 unlink 단계에서 경로를 다른 객체로 바꾸면 R5가 `REMOVED_OWN_CREATED_OBJECT`로 보고하며 **다른 객체 삭제**(`r5_foreign_object_still_present_after_cleanup=false`), 자신의 객체는 이동 보존, dirfd·quarantine 미사용 | 실행 관측(R5 가드 읽기 전용 import, unlink 직전 스왑 훅) |
| REB6-N03 | High | R5 파이프라인에 사후 재조회 정상 반환 + `confirmed=false`+내용 불일치를 주입하면 `completed=true`, `final_acceptance_transaction_committed=true`, `final_acceptance_post_commit_reread_verified=true`, `final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_confirmed=true` | 실행 관측(R5 파이프라인 읽기 전용 import, 메모리 내 반환 주입) |
| REB6-N04 | Medium | 샌드박스 확정 행 봉인 해시 변조 후 R5 `final_acceptance_state`는 `record_present=true`·`FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH`, R5 `recover`는 `final_acceptance_record_present=false`·`reason_code=RECORD_ABSENT`·action 미확정 | 실행 관측(R5 원장 읽기 전용 import, 샌드박스 변조 ledger) |
| REB6-OBS-01 | Low | 계약 `tie_break_requires_event_seq=true`인데 stage_events에서 명시 `seq` 필드를 전부 제거해도 동률이 배열 위치 2<3으로 `ok=true`·`order_proven=true`·증명에 `sequence_source` 없음 | 실행 관측(R5 phase/approval 읽기 전용 import) |

R5 기준선 37파일 `SHA256SUMS` 36/36 일치(sha256 `69b56259…d7dd`), R4 34/34·R3 34/34·R2 31/31·R1 27/27 일치, 임시 잔존 0. R5/R4/R3/R2/R1 폴더에는 어떤 쓰기도 하지 않았다(해시 전후 동일).

---

## 4. 합성 회귀시험 221/221

| 세대 | 그룹 | 시험 수 | PASS |
|---|---|---:|---:|
| 원본 | A·B·C·D·F·G·R·Z | 66 | 66 |
| R1 추가 | RE·RB·RC·RF·RI | 36 | 36 |
| R2 추가 | AP·SG·EV·TR | 28 | 28 |
| R3 추가 | OUT(6)·PA(5)·TS(3)·GO(5)·FT(6)·REC(4)·DEP(3)·POST(2) | 34 | 34 |
| R4 추가 | PA-06~10(5)·TS-04~06(3)·FT-07~12(6)·CF-01~04(4)·AR-01~03(3)·OUT-07~10(4)·POST-03(1) | 26 | 26 |
| R5 추가 | OUT-11~15(5)·TS-07~10(4)·FT-13~15(3)·POST-04~05(2) | 14 | 14 |
| **R6 추가** | **R6-OWN-01~05(5)·R6-CLN-01~03(3)·R6-FA-01~05(5)·R6-REC-01~03(3)·R6-SEQ-01(1)** | **17** | **17** |
| **합계** | | **221** | **221** |

- 시험 시각 19:12:11~19:13:01 KST(약 50초), `test-results.json` `total=221/passed=221/failed=0/all_pass=true`, `preserved_190_ids_preserved=true`, `preserved_204_ids_preserved=true`, `r6_new_tests_total=17`.
- `trace-consistency-check.json`: `plan_equals_results=true`, `results_equals_trace=true`, `preserved_130/164/190/204_ids_present=true`, `r5_new_ids_present=true`, `r6_new_ids_present=true`, `required_requirement_keys_present=true`, `result_failed_ids=[]`, `all_consistent=true`.
- 요구 추적 신규 키: `REB6-N01`·`REB6-N02`·`REB6-N03`·`REB6-N04`·`REB6-OBS-01` + `R6-OWN01~05`·`R6-CLN01~03`·`R6-FA01~05`·`R6-REC01~03`·`R6-SEQ01`.

### 4.1 R6 신규 시험 17건

| 시험 | 검증 목적 | 결과 |
|---|---|---|
| R6-OWN-01 | 가드가 `(path,dev,ino,work_unit_id)` 레지스트리로 기록한 작업 객체의 정상 교체 허용 | PASS |
| R6-OWN-02 | 레지스트리 기록 없는 기존 객체 변경 거부·내용/객체 보존 | PASS |
| R6-OWN-03 | 현재 파일 신원과 일치하는 호출자 토큰만으로는 변경 권한 미발생(`WRITE_REPLACE_OWNERSHIP_UNCONFIRMED`) | PASS |
| R6-OWN-04 | 과거/다른 작업 단위(R5) 생성 기록 또는 다른 작업 단위 명의 교체 거부(`WRITE_REPLACE_OWNERSHIP_OTHER_WORK_UNIT`) | PASS |
| R6-OWN-05 | 교체 거부 시 기존 파일 내용·`(dev,ino)`·디렉터리 구성 보존 | PASS |
| R6-CLN-01 | dirfd O_NOFOLLOW 재검증 → 격리 → fd 재검증 → unlinkat, nlink 1→0 확인, 자기 객체만 제거 | PASS |
| R6-CLN-02 | 재검증 직후 격리 전 경로 스왑 시 다른 객체를 격리·재검증에서 탐지, 원경로 복원·보존(삭제 없음) | PASS |
| R6-CLN-03 | dirfd 불가 시 삭제 포기·원위치 보존, unlinkat 실패 시 격리 항목 원경로 복원·잔존 보고 | PASS |
| R6-FA-01 | commit·사후 조회·내용 검증 모두 성공 → `POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_confirmed=true` | PASS |
| R6-FA-02 | commit 성공·사후 조회 예외 → commit/기록 보존, `UNCONFIRMED`, `content_verified=false`, 현재 수용 미승격, 새 연결 재조회는 완료 수용·재실행 금지 | PASS |
| R6-FA-03 | 조회 성공·내용 불일치(confirmed=false) 및 검사 실패(confirmed=true, check false) 모두 `POST_COMMIT_REREAD_MISMATCH`, 성공 승격 금지 | PASS |
| R6-FA-04 | 확정 행/사건 관계 오류 사유·실패 검사가 파이프라인 반환(`final_acceptance_post_state`·`mismatch_reasons`·`checks_failed`·`blocking_reasons`)까지 전파 | PASS |
| R6-FA-05 | 불일치/미확인 상태에서 자동 재실행·승인 재사용 금지(파이프라인 반환 및 영속 원장 recover 양쪽) | PASS |
| R6-REC-01 | 확정 기록 부재 시 recover가 `RECORD_ABSENT`·`record_present=false`·부재 후속 조치 반환 | PASS |
| R6-REC-02 | 확정 행 존재·내용 불일치 시 recover가 `record_present=true`·`RECORD_CONTENT_MISMATCH`·원장 사유/검사 목록/확정 행 그대로 전달 | PASS |
| R6-REC-03 | 부재와 내용 불일치의 action·reason_code·reason_class·후속 조치가 구분되고 둘 다 재실행·승인 재사용 금지 | PASS |
| R6-SEQ-01 | 사건 순번 계약(배열 위치 정식, 명시 seq 선택·위치 일치)과 누락 허용·불일치 거부 구현 일치 | PASS |

### 4.2 기존 204개 ID 보존 및 기대값·픽스처·설명 갱신 내역(투명 명세)

- **ID 전원 보존**: 204개 기존 ID 삭제·이름 변경 0건. 신규 17개 ID만 뒤에 추가(총 221).
- **의미 있는 기대값 변경**:
  1. `OUT-14` — 호출자 supplied 일치 `(dev,ino)` 토큰 교체 허용(R5) → **거부**(R6, 레지스트리 부재 `WRITE_REPLACE_OWNERSHIP_UNCONFIRMED`); 가드 생성 객체 교체의 `ownership_source`를 `GUARD_WORK_UNIT_OWNERSHIP_REGISTRY`로, 보조 토큰 불일치 케이스 추가.
  2. `FT-14` — 사후 조회 예외 케이스의 `final_acceptance_confirmed` **true→false**, `final_acceptance_content_verified=false`·독립 재검증 요구·재실행/승인 재사용 금지 확인 추가; 같은 ID에 조회 성공+내용 불일치·검사 실패 하위 사례 2종 추가.
  3. `FT-13` — 변조 확정 행의 recover 결과에 `record_present=true`·`reason_code`·`mismatch_reasons`·`checks` 전파 확인 추가(기존 봉인 해시·사건 순번·행 해시 검출 유지).
  4. `OUT-15` — R4 기준선 보호(34/34, 35파일) 유지 + **R5 기준선 보호**(dir/tmp/write-target 거부, SHA 36/36, 37파일)와 R6 정책 상수(`ownership_registry_key`, `caller_supplied_identity`, `unlink_mechanism`, `r6_new_protected_write_incidents_reported=0`) 확인 추가.
- **설명·계획 수치 갱신**:
  5. `OUT-01`·`TR-04`·`POST-01`·`POST-05` 설명을 최신 R6·765·221 기준으로 갱신(`OUT-01` "valid R6 output/tmp roots", `TR-04` "latest R6 dependency manifest", `POST-01` "final 765 post-validation", `POST-05` "R6 test descriptions current … 204 prior IDs preserved in 221 plan"). `POST-05` 기대 문자열도 R6/765/221/204로 갱신.
  6. 계획/결과/추적 총수 단언(`RE-05`, `RI-09`, `TR-02`, `POST-05` 등) 204→**221**, 보존 ID 확인 190 유지 + 204 추가, `STAGE_SEPARATION` 키를 `final_765_post_validation`·"765엔트리(728+R5 37)"로 갱신.
  7. `TR-04`·`DEP-02`·`DEP-03` 의존성 매니페스트 키를 `r6_execution_dependency_set`·`DM.R6_EXPLICIT_NON_AST_MODULES`로 갱신, R5→R6 관계 필드(`r5_ast_import_closure_count`·`r6_ast_import_closure_count` 등) 확인.
  8. `POST-04` R4 N06 정오표 검증은 R5 산출물(`emit_r4_counterexample_field_errata.py`·`r4-counterexample-field-errata.json`)을 기준선으로 읽어 동일하게 유지(R4 원본 무수정).
- **미변경**: 나머지 기존 시험 의미·단언은 R6 교정과 무관하므로 유지했고 221/221 통과했다.

---

## 5. 합성 EX-08급 통합 파이프라인 (`synthetic-pipeline-trial.json`, 19:13:16 KST)

- execution_id `EXEC-SYNTH-TRIAL-R6`, approval_record_id `SYNTH-TRIAL-APPROVAL-R6`(합성, 실제 발급 아님), `synthetic_only=true`, `real_execution=false`, `approval_issued=false`.
- 상태 전이 8단계: `REQUESTED → VALIDATED → AUTHORIZED → DISPATCH_MARKED → RUNNING → RESULT_CAPTURED → VERIFIED → COMPLETED`.
- 영속 사건 11개: `APPROVAL_CONSUMED`, `DISPATCH_OWNERSHIP_ACQUIRED`, `PRE_GO_GATES_VERIFIED`, `SPAWN_GATE_CONFIRMED`, `CHILD_SPAWNED`, `GO_SENT`, `RESULT_CAPTURED`, `EVIDENCE_RECORDED`, `EVIDENCE_SEALED`, `EXECUTION_COMPLETED`, **`FINAL_ACCEPTANCE_CONFIRMED`**(seq 11).
- 완료 전 검증 11개 조건 `confirmed=true`; GO 영속성 검증은 supervisor 결과 내 `go_persistent_verification`·`go_sent=true`.
- 최종 수용 확정(정상 경로): `final_acceptance_confirmed=true`, `final_acceptance_confirmation_recorded=true`, `final_acceptance_transaction_committed=true`, `final_acceptance_post_commit_reread_verified=true`, `final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_content_verified=true`, `final_acceptance_post_read_evaluation.verified=true`·`checks_all_true=true`·`required_checks_present=true`·`checks_failed=[]`, `final_acceptance_post_state.confirmed=true`(checks 4/4: `execution_row_binding`, `completion_event_sealed_receipt_recorded`, `sealed_receipt_matches_completion_event`, `confirmation_event_seq_bound`), `confirmation_event_seq=11`.

---

## 6. 보존 765엔트리 대조

| 항목 | 시험 구간(before→after) | 별도 사후(post-validation) |
|---|---:|---:|
| before | 19:09:14 KST | 19:09:14 KST |
| after | 19:13:11 KST | 19:13:15 KST |
| 엔트리 | 765 | 765 |
| 바이트 | 35,766,635 | 35,766,635 |
| changed / missing / added | 0 / 0 / 0 | 0 / 0 / 0 |
| 기존 598 / R1 28 / R2 32 / R3 35 / R4 35 / R5 37 동일 | true × 6 | true × 6 |
| 이전 693 / 728 합계 동일 | true | true |
| 연속 무변경 보증 | false (시점 간 동일성만 입증) | false |

765 = 기존 728(598 + R1 28 + R2 32 + R3 35 + R4 35) + R5 37(1,908,761 B). 중복 미제거 관리 집계이며 신규 동결 범위 승인이 아니다. R2 08:49 KST R1 4파일 덮어쓰기 사고 기록은 `R2_WRITE_INCIDENT_RECORD`에 `original_write_prohibition_complied=false`·`incident_disclosed=true`·`byte_restore_reported=true` 및 `r3/r4/r5/r6_new_protected_write_incidents_reported=0`으로 그대로 보존. R3 시작 시각 정오표(`R3_START_TIME_ERRATA`)와 R4 N06 계측 필드 정오표(`R4_N06_COUNTEREXAMPLE_FIELD_ERRATA`) 원본도 무수정 보존한다.

---

## 7. 실행 의존성 매니페스트 (`execution-input-manifest.json`)

- R6 AST import closure **9파일**: `bridge_approval.py`, `bridge_boundary.py`, `bridge_command_pins.py`, `bridge_evidence.py`, `bridge_ledger.py`, `bridge_phase_evidence.py`, `bridge_pipeline.py`, `bridge_precheck_guard.py`, `bridge_supervisor.py`.
- 명시 비-AST **3파일**: `bridge_manifest_verify.py`, `bridge_output_guard.py`, `bridge_test_child.py`.
- 관리 의존 집합 **12파일 / 478,152 B** — AST 9 + 명시 3, 중복 0. R2 11 → R3~R6 12 동일 집합(내부 변경만). R6 교정 도구 8파일(`run_bridge_r6_tests.py`, `reproduce_r6_prefix_counterexamples.py`, `emit_synthetic_trial_artifact.py`, `capture_r6_preservation_snapshot.py`, `compare_r6_preservation.py`, `post_validate_r6.py`, `build_execution_dependency_manifest.py`, `finalize_r6_validation.py`)은 `TOOL_NOT_EXECUTION_INPUT`.
- CB-FINAL 3집합 유지: `CB_FINAL_TRUST_BASELINE_5`(5) / `CB_FINAL_RUNTIME_MEASURE_5`(5) / `CB_FINAL_UNION_REFERENCE_6`(6, 관계 표현 전용·`new_frozen_scope_approved=false`).
- 보존 참조: bridge-01 원본 21, R1 28, R2 32, R3 35, R4 35, **R5 37**(신규 추가, 읽기 전용). `self_verification_on_build.ok=true`.

---

## 8. 경계·미확인 사항

- `approval_issued=false` · `REAL_EXECUTION_LAYER=NOT_READY` · `PRE_A=NOT_RUN` · `EXECUTION=BLOCKED` · 실제 제품 663건 NOT_RUN · `D-03` 완전 분리 · `/workspace/dart` 무변경(보호 목록·가드 시험으로 지지, 독립 호스트 실측 미수행).
- 실제 HK 승인 채널·외부 실행자·원장 위치·L3 실측은 미확정이며 이번 R6는 합성·정적 범위다. 독립 재실행·전 파일 원본 바이트 재해시는 Astra 검토 단계 몫이다.
- 미관측 과금·OS 전체 쓰기를 0으로 승격하지 않는다(카운터 출처 4분류 `MEASURED` / `CODE_PATH_BLOCKED` / `DECLARED` / `UNOBSERVED` 유지).
- R1~R5 원본 및 08:49 사고 기록은 변경·축소 없이 보존한다.
- REB6-N01~N04는 정적 계약 결함이었고 실제 보호 파일 손실·운영 사고는 관측되지 않았다. R6는 소유권 미확인·불확실 정리 잔존을 자동 삭제하지 않고 보존·보고하는 정책을 유지한다.
- 명시적 `seq` 필드 계약은 "배열 위치 정식 + 명시 seq 선택·존재 시 일치 필수"로 확정했으며, `seq` 자체를 필수 필드로 강제하지는 않는다(REB6-OBS-01 권고 중 첫 번째 선택지).
