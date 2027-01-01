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
