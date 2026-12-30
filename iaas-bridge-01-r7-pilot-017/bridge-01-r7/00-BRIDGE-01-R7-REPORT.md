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
