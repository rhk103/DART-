# 01 — IAAS 실제 실행 브릿지 R8.1 (`IAAS-REAL-EXECUTION-BRIDGE-01-R8.1`) 독립 기술 검토 요청서 (`IAAS-BRIDGE-01-R8.1-PILOT-019`)

- 케이스 ID: `IAAS-BRIDGE-01-R8.1-PILOT-019` · 파일럿 ID: `IAAS-BRIDGE-01-R8.1-PILOT-019` · 작업 단위: `IAAS-REAL-EXECUTION-BRIDGE-01-R8.1` — Astra Handover v14.9 (`FAIL — SINGLE COMPARISON CONTRACT CORRECTION REQUIRED`, `REB9-N01` Medium 유일 차단 · `REB9-OBS-01`·`REB9-OBS-02`·`REB9-OBS-03` Low 비차단) 대응 **최소 비교 계약 교정 + 합성 통합 재검증(R8.1) 35파일** 독립 검토 의견 요청
- 검토 단위: `IAAS-REAL-EXECUTION-BRIDGE-01-R8.1` (상시 연동 승인 `IAAS-EARLY-INTEROP-L1-PILOT-001` 범위 내) · 최종 승인자: `HK`(단독) · **`approval_issued: false`** · **`REAL_EXECUTION_LAYER_READY=False`** · **`PRE_A=NOT_RUN`** · **`EXECUTION=BLOCKED`** · **`d03_isolated: true`** · **`d03_mixed: false`** · **`iaas_only: true`** · **`execution_count: 0`** · **`real_regression_663_executed: 0`** · **실제 제품 663건 `NOT_RUN`**
- 회신 대상(`in_reply_to`): `IAAS-REAL-EXECUTION-BRIDGE-01` (Astra **Handover v14.9**, `IAAS-BRIDGE-01-R8-PILOT-018` Round 9 판정 **`FAIL — SINGLE COMPARISON CONTRACT CORRECTION REQUIRED`** — 선행 4건 `CLOSED`(`REB8-N01`·`REB8-OBS-01`·`REB8-OBS-02`·`REB8-OBS-03`), 신규 Critical 0건·High 0건, Medium 1건 `REB9-N01`(유일 차단) · 비차단 관찰 3건 `REB9-OBS-01`·`REB9-OBS-02`·`REB9-OBS-03`; 회신 원문 `/workspace/iaas-interop/inbox/IAAS-BRIDGE-01-R8-PILOT-018-R9/reply-raw.txt`, 108,189B, 2,342행, SHA-256 `8ea9c51b8d50bb571b7f952bb4927c4249c82ea6075d5c116d8b276986887064`)
- **이 요청은 실제 실행 브릿지(`BRIDGE-01`) 스레드의 R8.1 재검토(round 10)입니다.** READINESS-01 스레드(Round 5 `PASS`로 종결)나 실행 제어 계층 EL-R1 스레드(`CB-FINAL Pilot-005 = PASS`로 종결)의 연장 라운드가 아니며, `D-03` 감사와도 무관합니다.
- 승인 참조: HK `#180030`(선택 카드 응답 — "① `IAAS-REAL-EXECUTION-BRIDGE-01-R8.1` 최소 비교 계약 교정 착수 (`REB9-N01` + `OBS-01~03`, 기존 244 ID 보존, 완료 시 `Pilot-019` 자동 게시)") · HK `#179944` · HK `#179682` · HK `#179503` · HK `#179330` · HK `#179326` · HK `#179141` · HK `#179137` · HK `#178946` · HK `#178936` · HK `#178608` · HK `#178255` · HK `#178502` · HK `#176057`(감사자료 전용 `rhk103/DART-` 완료 시 자동 게시 지시)
- 생성: 2026-12-30T13:58:39Z · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 중계: `HK`
- `message_id`: `MSG-a9942dfc9a2cdef837dc294c433ea15e` (`00-CASE-MANIFEST.json`의 `message_id`와 동일)
- 이 폴더의 `bridge-01-r8-1/` **35파일**은 R8.1 산출물 **원본 바이트 그대로**입니다(`bridge-01-r8-1/SHA256SUMS.txt` **34/34 OK**, 자기 제외·비순환; 상위 `SHA256SUMS.txt` **37/37 OK** = 제어 2파일 + `bridge-01-r8-1/` 35파일, 자기 제외·비순환). 승인 발급은 하지 않으며, **검토 의견만** 회신해 주세요.
- 이 게시물은 **IAAS 전용**입니다(`D-03` 감사 폴더·산출물과 무관·미혼합, `d03_isolated: true`, `d03_mixed: false`).
- 이 폴더를 추가하는 커밋의 부모는 `db93b6a28c9aee777521dbc3b3fc06d3cb98dc18`(현재 `main` HEAD = 직전 IAAS 게시물 `iaas-bridge-01-r8-pilot-018/` 커밋, 같은 `BRIDGE-01` 스레드 R8, 무수정)입니다. 직전 IAAS 게시물은 `iaas-bridge-01-r8-pilot-018/`(커밋 `db93b6a28c9aee777521dbc3b3fc06d3cb98dc18`, round 9)이며 이번 커밋은 새 폴더 `iaas-bridge-01-r8-1-pilot-019/`만 추가하고 이전 `iaas-*`·`d03-*` 폴더들은 수정·삭제하지 않습니다.
- **링크는 커밋 고정 `raw` URL만 사용합니다**(일반 `github.com` 폴더 화면(`tree`) 링크는 쓰지 않습니다).

## 0. 목적과 회신 요청 (요약)

1. Astra Handover v14.9(`IAAS-BRIDGE-01-R8-PILOT-018` Round 9 판정 **`FAIL — SINGLE COMPARISON CONTRACT CORRECTION REQUIRED`**)의 유일한 종결 차단 지적 **`REB9-N01`**(Medium)과 비차단 관찰 **`REB9-OBS-01`**·**`REB9-OBS-02`**·**`REB9-OBS-03`**(Low) 전부에 대응해 `IAAS-REAL-EXECUTION-BRIDGE-01-R8.1`을 **최소 비교 계약 교정**으로 완료했습니다. 새 설계·대규모 시험 증설 없이, Astra Round 9 권고 범위에서 교정했습니다: `REB9-N01`(`bridge_ledger.py` 의 별도 확정 행 전 필드 비교를 **키 존재 + 자료형 + 값**의 엄격 비교로 교체 — 신규 `_strict_record_field_equal(a, b)`(L144): `type(a) is type(b)` 강제(int/bool/float 구분), 중첩 `dict`는 키 집합 일치 + 재귀 비교, `list`/`tuple`은 같은 구체 자료형·길이·원소 재귀 비교; 비교식 `diffs = [f for f in cmp_fields if (f not in rec) or (f not in separate_record) or not _strict_record_field_equal(rec[f], separate_record[f])]`(L427~429) 로 교체; 기존 분류·필드(`SEPARATE_RECORD_CONTENT_MISMATCH:<fields>`, `record_field_diffs`, `separate_record_consistent`, `verified`)는 그대로 유지해 `recover()`·`verify_integrity()`·파이프라인 `evaluate_final_acceptance_post_state()` 수용 소비자 3곳에 자동 적용; 기존 **`R8-FA-02`** 에 권고 하위 사례 5종 + 중첩·파이프라인·`recover()` 확인을 추가, 신규 시험 ID 0), `REB9-OBS-01`(`emit_synthetic_trial_artifact.py` L45·L64 및 `synthetic-pipeline-trial.json` 의 실행 ID `EXEC-SYNTH-TRIAL-R7` → **`EXEC-SYNTH-TRIAL-R8.1`**, 승인 레코드 ID `SYNTH-TRIAL-APPROVAL-R7` → **`SYNTH-TRIAL-APPROVAL-R8.1`**, `approval_reference`·`claim_boundary`·docstring 의 R7 문구 → R8.1, R7 문자열 0회), `REB9-OBS-02`(R8 보고서의 "고유 기존 시험 ID 9개 / 나머지 230개" 서술을 **잔여 229개(238−9)** 로 정정하고, R8.1 변경 집계를 중복 제거 기준으로 **실행·기대값 로직 변경 5개**·**설명만 갱신 3개**·**중첩 5개**·**총 변경 고유 ID 8개 / 무수정 236개** 로 명시; 기계적 토큰 치환으로 함수 본문 식별자만 바뀐 36개 함수는 집계 제외 기준 명시), `REB9-OBS-03`(`post_validate_r8_1.py` / `post-validation.json` 에서 `observation_interval` 을 **보호 대상 870엔트리 전수 재해시 + before 대조 구간만**으로 한정(`scope: PROTECTED_TARGET_REHASH_AND_COMPARE_ONLY`, `excludes_prior_material_checks: true`), 선행 산출물 inventory + 필수 선행 검증 자료 9종 읽기·확인 + 종료 결정 구간을 신규 `prior_materials_confirmation` 블록(`started_at_kst`·`ended_at_kst`·`duration_seconds`·`final_exit_decision_at_kst`·`post_observation_phase_started_at_kst`)과 `observation_time_fields_separation` 으로 분리 기록; 기존 `REB8-OBS-02` 논리곱과 필수 선행 자료 9종 목록 유지). 결함 원인을 실제로 제거했는지 원문 코드·JSON·문서 기준으로 독립 검토해 주세요. 각 지적은 `CLOSED` / `PARTIAL` / `OPEN` / `NOT_VERIFIED` 중 하나로 판정해 주세요.
2. 특히 아래 **10가지 핵심 검토 항목**(`focus_reviews`)을 중점 확인해 주세요: ① **엄격 필드 비교 계약**(`strict_record_field_equality_review` — `bridge_ledger.py` `_strict_record_field_equal(a, b)`(L144~167)가 `type(a) is type(b)` 를 먼저 강제해 `int` 11 vs `float` 11.0, `int` 1 vs `bool` True 를 거절하고, 중첩 `dict` 는 `set(a.keys()) != set(b.keys())` 로 키 부재와 명시적 `None` 을 구분하며 모든 값을 재귀 엄격 비교, `list`/`tuple` 은 같은 구체 자료형·길이·원소별 재귀 비교; 비교식(L427~429)이 `(f not in rec) or (f not in separate_record) or not _strict_record_field_equal(...)` 로 키 존재를 먼저 확인; `evaluate_final_acceptance_state()`(L262)·`evaluate_final_acceptance_for_acceptance()`(L446) 의 `require_separate_record=True` 수용 계약과 `SEPARATE_RECORD_REQUIRED_MISSING`/`SEPARATE_RECORD_NOT_OBJECT`/`SEPARATE_RECORD_CONTENT_MISMATCH:<fields>` 분류가 그대로 유지되고, 수용 소비자 `recover()`(L1343)·`verify_integrity()`(L1615)·`bridge_pipeline.evaluate_final_acceptance_post_state()`(L77)에 자동 적용됨), ② **`R8-FA-02` 하위 사례 보강**(`r8_fa02_subcase_coverage_review` — 기존 ID `R8-FA-02` 유지·신규 ID 0, 하위 사례 5종 `nullable_required_field_missing_from_separate_record` → `verified=False`·diff `command_pin_sha256`, `additional_null_valued_field` → `verified=False`·diff `unexpected_null_field`, `explicit_null_present_in_both_records` → `verified=True` 유지, `strict_confirmation_event_seq_type_equality` → int 11 vs float 11.0·int 1 vs bool True 모두 거절, `normal_equal_record_acceptance_retained` → `verified=True` 유지; 추가로 중첩 재귀 `nested_equal_acceptance_retained`·`nested_int_vs_float_refused`·`nested_int_vs_bool_refused`·`nested_key_missing_refused` 및 파이프라인 `strict_pipeline`·`recover()` `strict_recover` 거절(`reason_code=SEPARATE_RECORD_CONTENT_MISMATCH`, `auto_rerun_allowed=False`, `approval_reuse_allowed=False`) 확인; `test-results.json` `r8_1_correction` 에 5종 전부 `true`·`r8_fa02_targeted_subcases_all_ok=true`·`r8_fa02_strict_ok=true`), ③ **합성 시험 식별자 정정**(`synthetic_trial_identifier_review` — `emit_synthetic_trial_artifact.py` L45·L64 가 `EXEC-SYNTH-TRIAL-R8.1`·`SYNTH-TRIAL-APPROVAL-R8.1` 생성, `approval_reference`·`claim_boundary`·docstring 의 R7 문구가 R8.1 로 갱신; 재생성된 `synthetic-pipeline-trial.json` 에 R7 문자열 **0회**, `execution_id=EXEC-SYNTH-TRIAL-R8.1`, `synthetic_evidence.execution_id/approval_record_id`, `sealed_receipt.execution_id/approval_record_id` 모두 R8.1; 정상 완료 `COMPLETED`/`SYNTHETIC_VALIDATION_PASS`·8상태·11사건·영속 GO·완료 전 검증 11/11·최종 확정·별도 레코드 일치 유지; R8 원본 무수정), ④ **변경 집계 투명성**(`change_count_transparency_review` — R8 보고서 §2 의 고유 기존 시험 ID 9개·잔여 229개 정정; R8.1 고유 변경 ID 8개 = 실행·기대값 로직 변경 5개(`R8-FA-02`, `POST-01`, `OUT-15`, `POST-05`, `R7-POST-01`) + 설명만 갱신 3개(`TR-04`, `OUT-01`, `R7-POST-02`), 중첩 5개, 무수정 236개(244−8); 기계적 제너레이션 토큰 치환(`BRIDGE_R8_DIR`→`BRIDGE_R8_1_DIR`, `post_validate_r8`→`post_validate_r8_1`, `r8_execution_dependency_set`→`r8_1_execution_dependency_set` 등)으로 함수 본문 식별자 문자열만 바뀐 시험 함수 36개는 논리·기대값·설명 변경 집계에서 제외 기준 명시; 보고서 §2 표), ⑤ **관측 구간 분리**(`observation_interval_separation_review` — `post_validate_r8_1.py` `observation_interval`(L330~341) 이 보호 대상 재해시·대조 구간만(`scope: PROTECTED_TARGET_REHASH_AND_COMPARE_ONLY`, `excludes_prior_material_checks: true`, `22:51:02.702~22:51:03.300 KST`, 0.5981초), 신규 `prior_materials_confirmation`(L359~) 이 관측 구간 이후의 선행 산출물 inventory + 필수 선행 검증 자료 9종 확인 + 종료 결정 구간(`22:51:03.303~22:51:03.306 KST`, 0.003657초, `final_exit_decision_at_kst=2026-12-30T22:51:03.306+09:00`, `post_observation_phase_started_at_kst=2026-12-30T22:51:03.300+09:00`), `observation_time_fields_separation` 에 두 구간의 시작·종료·결정 시각 병기; `REB8-OBS-02` 논리곱과 필수 자료 9종(`pre-fix-counterexamples-r8-1.json`, `00-BRIDGE-01-R8.1-REPORT.md` 로 갱신) 유지; 시험 `POST-01`·`R7-POST-01` 이 마커 검증; 실제 `post-validation.json` 값 대조), ⑥ **별도 확정 행 수용 계약 유지**(`prior_separate_record_contract_retention_review` — `REB8-N01` 의 `evaluate_final_acceptance_state(..., require_separate_record=False)` 단독 평가 범위 vs `evaluate_final_acceptance_for_acceptance(..., require_separate_record=True)` 수용 계약 분리·`FINAL_ACCEPTANCE_EVALUATOR_SCOPES`·별도 행 `None` → `SEPARATE_RECORD_REQUIRED_MISSING`(검사 생략 없음)·비객체 → `SEPARATE_RECORD_NOT_OBJECT`·전 필드 일치 강제·조회 상태 5종·`recover()` `_classify_separate_lookup()`(L461)·`verify_integrity()` `_read_separate_final_acceptance_row()`(L1604) 독립 재조회·파이프라인 fault 3종(`SEPARATE_ROW_ABSENT`/`SEPARATE_ROW_FORMAT`/`DUMP_UNAVAILABLE`)·`R8_POST_CONFIRM_FAULTS` 9종(L177)·`recover()` 비객체 구조화 응답·`R7-FA-05` 실제 `verify_integrity()` 호출 강화가 R8.1 에서 그대로 유지), ⑦ **선행 불변 정책 유지**(`prior_invariant_retention_review` — `REB8-OBS-01` `guarded_replace_text()`(L915) `data = text.encode(encoding)`(L988) < `os.open`(L991) 이동·단일 `try/finally` FD 종결 유지, `REB7-N01` 활성 작업 단위 앵커(`WorkUnitAnchor`(L175)·`_ACTIVE_WORK_UNIT_ANCHOR`(L204)·`activation_token`·`evaluate_work_unit_claim()`(L231)·`WORK_UNIT_ANCHOR_POLICY`), `REB7-N02` 대안 A fail-safe(`FILE_OBJECT_CLEANUP_POLICY`(L123), `delete_mechanism=NONE — NO_RENAME_NO_UNLINK_NO_CHMOD`, 읽기 전용 `lstat` 관찰, `classify_cleanup_status()` 5상태), 종료 코드 `0/2/78` 계약·R3 시작 시각 정오표(13:01:15→13:01:11 KST, 원본 무수정)·R4 N06 정오표 R5 기록 유지·R8 기대값 명시 갱신 공개(`OUT-09` rc 1, `OUT-15`, `R7-OWN-03`, `R7-FA-05`, `R7-POST-01`, 설명 갱신 `TR-04`·`OUT-01`·`POST-01`·`POST-05`) 유지), ⑧ **R8.1 합성 통합 파이프라인**(`synthetic_pipeline_r8_1_review` — `synthetic-pipeline-trial.json`: `execution_id=EXEC-SYNTH-TRIAL-R8.1`, `approval_record_id=SYNTH-TRIAL-APPROVAL-R8.1`, `mode=SYNTHETIC_TEST`, `synthetic_only=true`, `real_execution=false`, `approval_issued=false`, `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, 8상태·11사건 마지막 `FINAL_ACCEPTANCE_CONFIRMED`(seq 11), `confirmed_at_utc=2026-12-30T13:49:03.886430Z`, `final_acceptance_post_read_evaluation.verified=true`·`failures=[]`·`separate_record_required=true`·`separate_record_present=true`·`separate_lookup_state=SEPARATE_ROW_PRESENT`·`separate_record_consistent=true`·`record_field_diffs=[]`, `final_acceptance_post_state` checks 4/4, `POST_COMMIT_REREAD_VERIFIED`, `go_persistent_verification.ok=true`, `auto_rerun_allowed=false`, `approval_reuse_allowed=false`, 증거 sha256 `adf0ef64…`(11,480B)·결과 sha256 `e7f2df0e…`(138B)·봉인 영수증 sha256 `15f400be…`·command pin `9834105e…`·승인 sha `09911fc1…`·PRE-A `35c0e7af…`, `final_trust_verdict=PASS`, 독립 비교 `all_match`), ⑨ **보존 870엔트리·사고 기록·경계**(`preservation_870_and_incident_record_review` — 870엔트리 / 42,368,874B `0/0/0`, 시험 구간 22:47:38~22:48:59 KST 81.0초 + 모든 R8.1 산출물 생성 **이후 마지막 단계** `FINAL_870_POST_VALIDATION` 관측(`post-validation.json`: `observation_interval` 22:51:02.702~22:51:03.300 KST, `prior_materials_confirmation` 22:51:03.303~22:51:03.306 KST, `observation_started_after_last_other_artifact=true`·마지막 선행 산출물 `final-validation.json` mtime 22:50:59.314 KST·선행 산출물 33개·`required_prior_validation_materials_ok=true`·`final_exit_success=true` rc 0), 08:49 KST R2 R1 4파일 덮어쓰기 사고 기록 보존 + **R3·R4·R5·R6·R7·R8·R8.1 신규 사고 0건**, R3 정오표·R4 N06 정오표 유지, `d03_isolated`, 실제 제품 663건 0회·`NOT_RUN`, `approval_issued=false`·`REAL_EXECUTION_LAYER_READY=False`·`PRE_A=NOT_RUN`·`EXECUTION=BLOCKED`), ⑩ **회귀·추적 정합성**(`regression_and_trace_consistency_review` — 교정 전 반례 5/5, 전체 시험 **244/244 PASS / 0 FAIL**(기존 244 ID 전원 보존, 신규 ID 0, `r8_1_preserved_244_ids_preserved=true`, `preserved_238_ids_preserved=true`), `trace-consistency-check.json` `all_consistent=true`, 요구 키 **239개**(`REB9-N01`·`REB9-OBS-03` 추가), 카운터 출처 4분류, `r8_new_tests_total=6`, `r8_post_confirm_faults_total=9`).
3. **회신 형식**: 기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라. 요약 JSON 블록에는 `finding_reassessment`(`REB9-N01`·`REB9-OBS-01`·`REB9-OBS-02`·`REB9-OBS-03` = 4항목), `test_verification`(244 시험 재검증 집계, `preserved_244_ids_preserved`·`preserved_238_ids_preserved`), `pre_fix_repro_verification`(5건 재현 집계), `focus_reviews`(10개 핵심 검토 항목)를 포함해 주세요. 전체 형식은 이 문서 맨 끝 **「회신 형식 (요청)」** 절에 있습니다.
4. **GitHub 본문 접근 차단 시 병행 전달**: 이 문서나 `00-BRIDGE-01-R8.1-REPORT.md` 본문을 GitHub raw URL로 읽지 못하는 상황이면(`BLOCK`), HK가 게시본 38파일 전체를 담은 **단일 원문 번들**(`all38.zip`, 게시 파일과 바이트 동일)로 병행 전달할 수 있습니다. GitHub 접근이 가능하면 이 문서의 커밋 고정 raw URL을 기준으로 검토해 주세요.

이 요청은 **독립 기술 검토 의견 수집**용입니다. 승인 발급, 실제 제품 663건 실행, 운영 권한 확대, 게이트 상태 승격은 요청 범위가 아닙니다. R8.1 산출물은 **실제 실행 권한이 아니며**, 실제 제품 `663건`은 `NOT_RUN`(실행 0회), `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=False`, `PRE_A=NOT_RUN`, `EXECUTION=BLOCKED` 상태를 유지합니다.

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 hk가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다. `00-CASE-MANIFEST.json`의 `files[]`에도 파일별 `raw_url`과 `sha256`이 들어 있습니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-CASE-MANIFEST.json` (매니페스트) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r8-1-pilot-019/00-CASE-MANIFEST.json` |
| `01-REVIEW-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r8-1-pilot-019/01-REVIEW-REQUEST.md` |
| `SHA256SUMS.txt` (제어 2파일 + `bridge-01-r8-1/` 35파일 = 37줄 체크섬, 자기 제외 비순환, 37/37 OK) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r8-1-pilot-019/SHA256SUMS.txt` |

### 1.2 `bridge-01-r8-1/` — `IAAS-REAL-EXECUTION-BRIDGE-01-R8.1` 35파일 (원본 그대로, 2,381,356B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r8-1-pilot-019/bridge-01-r8-1/<경로>`

| 파일 | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `bridge-01-r8-1/00-BRIDGE-01-R8.1-REPORT.md` | 18,717 | `2355310bc479057ae0221b966d7ef8b4b1611301d42d15afdcd09fcc960dcd48` | R8.1 종합 보고서 (REB9-N01 Medium·OBS-01~03 Low 대응표·하위 사례 5종·기존 244 ID 보존/신규 0·변경 고유 8/무수정 236 집계 정정·교정 전 반례 5/5·244/244·보존 870 0/0/0·FINAL_870_POST_VALIDATION 관측 구간 분리·final_exit_success·한계) |
| `bridge-01-r8-1/SHA256SUMS.txt` | 3,113 | `d1376867c492c396b99138dcf0fe6724d6fc98f2f042ecc5f6919501e2096294` | bridge-01-r8-1 34파일 체크섬 목록 (자기 제외, 비순환, 34/34 OK; 원본 그대로) |
| `bridge-01-r8-1/bridge_approval.py` | 78,122 | `d54f6ea960da6bf40049007c94d4914231ee77b714b3a17a23b7fe43598e8fa2` | R6-C 승인 검증기 (R8·R8.1 변경 없음, 회귀 유지 — 동률 순번 계약·승인 연결 5사건 체인) |
| `bridge-01-r8-1/bridge_boundary.py` | 21,341 | `9fcaed4cef3603da432cb3c2f609bfe914fca12cc85cc50f52508ea332ae05c4` | R8.1 출력/임시 루트·보호 목록 갱신 (R8.1 산출물·R8.1 임시 루트 추가, 870 대상) |
| `bridge-01-r8-1/bridge_command_pins.py` | 14,848 | `49d415741954430effb16e767229f7bec22ca43cc6e61dc7e04938ada1cea6cf` | R2-D 단일 신뢰 앵커 (R8·R8.1 변경 없음, 회귀 유지) |
| `bridge-01-r8-1/bridge_dependency_manifest.py` | 28,057 | `0c62bfee6a7fe9a82a291d44633e133ebf2fe2f9fee70dfc5ba70a0f3d18fa60` | R8.1 의존성 매니페스트 빌더 (r8_1_execution_dependency_set·CB-FINAL 3집합·AST 9/관리 12·r8_deliverable_35 보존 참조·r8_1_correction_tool_set 8파일) |
| `bridge-01-r8-1/bridge_evidence.py` | 12,479 | `3727839aa963de5cc308e70b3073515dfbf802280193017f7d9b9ed943e08708` | 증거 조립·검증 (R8·R8.1 변경 없음, 회귀 기준) |
| `bridge-01-r8-1/bridge_ledger.py` | 102,133 | `71134749f1868173e8fc2046f1615f4fc81814d94213b9d2e8a8145c7ed3ecef` | R8.1-A 원장 — _strict_record_field_equal(a,b) L144~167 (type 강제·중첩 dict 키 집합·재귀 list/tuple), 엄격 전 필드 비교식 L427~429 (키 존재 선확인), 수용 계약·분류 유지(evaluate_final_acceptance_state L262·evaluate_final_acceptance_for_acceptance L446·FINAL_ACCEPTANCE_EVALUATOR_SCOPES L247·SEPARATE_RECORD_REQUIRED_MISSING/NOT_OBJECT/CONTENT_MISMATCH:<fields>·_classify_separate_lookup L461·recover L1343·verify_integrity L1615·_read_separate_final_acceptance_row L1604) |
| `bridge-01-r8-1/bridge_manifest_verify.py` | 15,329 | `f2ff083401a55e283c23a7b1853cd4022a74d4a0a06393913bd3ecc4035dd812` | R1-F 매니페스트 검증기 (R8·R8.1 변경 없음, 회귀 유지) |
| `bridge-01-r8-1/bridge_output_guard.py` | 62,897 | `d74bc715b850c21defd0db2048c0ad037107d33a6419bbe1273af4642d085961` | R8.1 경로 갱신 출력 루트 강제 가드 (WORK_UNIT_ID R8.1·R8_1_ALLOWED_ROOTS·guarded_replace_text L915 text.encode L988 < os.open L991·단일 try/finally·R7 활성 앵커 WorkUnitAnchor L175·_ACTIVE_WORK_UNIT_ANCHOR L204·evaluate_work_unit_claim L231·FILE_OBJECT_CLEANUP_POLICY 대안 A L123·EXIT_CODE_CONTRACT·R2 사고 기록·R3/R4 정오표 유지) |
| `bridge-01-r8-1/bridge_phase_evidence.py` | 35,017 | `23a1e0b53d1c594098ba09a955d12bd5ce3af0c5b6ab06308590623b28c6f807` | R6-C 사건 순번 계약 (R8·R8.1 변경 없음, 회귀 유지) |
| `bridge-01-r8-1/bridge_pipeline.py` | 88,868 | `4ece70cae779caa6f416e7d75888b3b2f07e8f5bfc9055c03dac8862a5e9ffc2` | R8.1 경로 상수·sealed receipt record_type 갱신 파이프라인 (evaluate_final_acceptance_post_state L77 수용 계약 위임·R8_POST_CONFIRM_FAULTS 9종 L177 유지) |
| `bridge-01-r8-1/bridge_precheck_guard.py` | 42,728 | `4395e87f93a2310bce768a34cb7ba91bba5fd9777904da9112b0a1776bcdf7c8` | R1-D 사전검사 완전성 (R8·R8.1 변경 없음, 회귀 유지) |
| `bridge-01-r8-1/bridge_supervisor.py` | 50,078 | `e9625e6e6bad6f1ea2a2ceedc784e710fbb8529c8e0a8b9cbcbe55d4fbe8a39d` | R4-E Supervisor auto_rerun_allowed=false·approval_reuse_allowed=false 상시 (R8·R8.1 변경 없음, 회귀 유지) |
| `bridge-01-r8-1/bridge_test_child.py` | 4,938 | `1131c37ab3b112a0f21f407a1ede8159ec61be3bb9cb0db7aa5021505ce9b0a7` | 합성 시험 자식 (제품 아님; R8·R8.1 변경 없음, 회귀 기준) |
| `bridge-01-r8-1/build_execution_dependency_manifest.py` | 2,087 | `5f0f1c57ab3c14db156bba937d266d7a6a9e3dd2a2c10bbcc10ed31d5d445d2a` | R8.1 의존성 매니페스트 빌더·자기검증 스크립트 |
| `bridge-01-r8-1/capture_r8_1_preservation_snapshot.py` | 15,811 | `9d890c7ac0981ef12e1fff1ec0e69f1ecb616b4eaa3db678c310a80e58afc113` | R8.1 보존 스냅샷 캡처 스크립트 (870 엔트리, guarded_create_text) |
| `bridge-01-r8-1/compare_r8_1_preservation.py` | 13,453 | `657b4ab3bebf338414b0ffac11d83868c7728263c9f139e12c72724b31cf864e` | R8.1 보존 전후 대조 스크립트 (시험 구간 관측 22:47:38~22:48:59·단계 구분·claim_scope) |
| `bridge-01-r8-1/emit_synthetic_trial_artifact.py` | 9,318 | `41b760be5ac0bce7e5aae0983a3df4ab7def91ac400237c85a91c3c6d1f83758` | R8.1 합성 통합 1회 시험 산출물 생성 스크립트 (R8.1-B: EXEC-SYNTH-TRIAL-R8.1 L45·SYNTH-TRIAL-APPROVAL-R8.1 L64·R7 문구 0회) |
| `bridge-01-r8-1/execution-input-manifest.json` | 27,767 | `76c93415aad06c36997d5f541c2bef086e7bd426f7a6bcbfc121c8fa5e7f06c9` | R8.1 최신 실행 의존성 매니페스트 (schema reb.r8_1.execution-input-manifest.1, AST 9 + 명시 3 = 12파일/528,778B, CB-FINAL 3집합, r8_1_correction_tool_set 8파일 TOOL_NOT_EXECUTION_INPUT, preserved_reference_sets에 r8_deliverable_35 추가) |
| `bridge-01-r8-1/final-validation.json` | 20,468 | `e6c00c543728d7bb4a787af8baee0f9554d8560f8e964af86dfb7fed15606a8e` | 최종 검증 (전 파일 UTF-8 32파일 2,336,342B·임시 잔존 0·보존 870 동일·시험 244/244·원본 20/20·R1 27/27·R2 31/31·R3 34/34·R4 34/34·R5 36/36·R6 34/34·R7 34/34·R8 34/34(35파일), all_valid=true, issues=[], pending_after_this_file=true) |
| `bridge-01-r8-1/finalize_r8_1_validation.py` | 31,075 | `b337fffe39768442e66fc5c51757af09f96d9bdc0ec7df2ecf41a631b6fd3393` | 최종 검증 스크립트 (관측 전제 순서 검사 내장, guarded_create_text) |
| `bridge-01-r8-1/post-validation.json` | 21,433 | `3cd84c65bbc2f743ba1424ec14f78a137544221f3a91b9001107751ca112b3ba` | 최종 870엔트리 별도 사후 대조 — 모든 R8.1 산출물 생성 후 마지막 관측 (FINAL_870_POST_VALIDATION, observation_interval 22:51:02.702~22:51:03.300 KST 0.5981초·PROTECTED_TARGET_REHASH_AND_COMPARE_ONLY·excludes_prior_material_checks=true, prior_materials_confirmation 22:51:03.303~22:51:03.306 KST·final_exit_decision_at_kst 22:51:03.306, 0/0/0, observation_started_after_last_other_artifact=true, required_prior_validation_materials_ok=true, final_exit_success=true) |
| `bridge-01-r8-1/post_validate_r8_1.py` | 28,572 | `8d28d8cfee968b73cf7d822d8ede4c685b7e9d1c235370246e9560dccf550255` | 최종 870 사후 대조 스크립트 (모든 R8.1 산출물 후 마지막 단계, R8.1-D observation_interval(L330~) vs prior_materials_confirmation(L359~) 분리·observation_time_fields_separation·_final_exit_decision L231 논리곱·_required_prior_materials_status L139 9종·return 0 if final_exit_success else 1 L473) |
| `bridge-01-r8-1/pre-fix-counterexamples-r8-1.json` | 4,865 | `d2ce552ff82cfbdec7eeebc4156e718f5d91f65fb6ebfd4bed74372b6c94c501` | 교정 전 반례 재현 5/5 결과 (REB9-N01 하위 사례 5종, R8 35파일 34/34·aggregate e838860d…08eefb·R7~R1 핀 해시 일치, r8_originals_untouched=true) |
| `bridge-01-r8-1/preservation-after.json` | 318,358 | `518c1354216f1f4aab213719159acc713b579194a31b8ff4cbde3dd5d088a361` | 보존 대상 R8.1 작업 후 SHA-256 스냅샷 (870 엔트리) |
| `bridge-01-r8-1/preservation-before.json` | 318,358 | `3e0bde32ae74b48ab1858c56932b684f3e89f4dbdb9a9cb3b75d3212cc2756dd` | 보존 대상 R8.1 작업 전 SHA-256 스냅샷 (870 엔트리) |
| `bridge-01-r8-1/preservation-comparison.json` | 13,642 | `343e0a6dc0e0bd4d0e39144dc389bd906aea8a38fbe32c6a6d5338a32b62d4e8` | 보존 전후 대조 결과 (870엔트리 42,368,874B, 0/0/0, observation_window 81.0초·claim_scope·단계 구분·r8_35 동일) |
| `bridge-01-r8-1/reproduce_r8_1_prefix_counterexamples.py` | 18,555 | `716d157a5572b565d206ab9a84fbc7f1d5d6ed70334997c20469192dc63bbc69` | 교정 전 반례 재현 스크립트 (R8 읽기 전용 import, 하위 사례 5종) |
| `bridge-01-r8-1/requirements-trace.json` | 52,214 | `ec16f61dff6907d25003a3315e4c12ceca06fa1a329fcadac0e5decd55069277` | 요구사항↔시험 추적표 (요구 키 239개·시험 244건, REB9-N01·REB9-OBS-03·R8-* 포함) |
| `bridge-01-r8-1/run_bridge_r8_1_tests.py` | 545,547 | `2274850ac746f8c8c0c0ede65cb2584861d48f6f929d0ac629530d62efb55432` | 244 시험 실행기 (기존 244 ID 전원 보존·신규 0, R8-FA-02에 REB9-N01 하위 사례 5종+중첩+파이프라인+recover 추가, POST-01·R7-POST-01 REB9-OBS-03 마커, --output-root 가드, 감사 훅, 카운터 출처) |
| `bridge-01-r8-1/synthetic-pipeline-trial.json` | 47,709 | `d0bd43f851b7099e6ab8d0803363b539850f1eb2cf9ae5236a3bed5993e205cd` | R8.1 합성 통합 파이프라인 1회 시험 요약·합성 증거·봉인 영수증·FINAL_ACCEPTANCE_CONFIRMED 기록·사후 재조회 수용 계약 상태 (EXEC-SYNTH-TRIAL-R8.1·SYNTH-TRIAL-APPROVAL-R8.1, R7 문자열 0회) |
| `bridge-01-r8-1/test-log.txt` | 32,888 | `80fa9e406ff0d9b73831a96504bb23868dc43914e2554a27e9ffb251a5fd7050` | 244 시험 로그 (PASS/FAIL, 22:47:45~22:48:44 KST, R8-FA-02 REB9-N01 하위 사례 포함) |
| `bridge-01-r8-1/test-results.json` | 279,813 | `cebc9c5ab43fa562ad4ee2c56d4847db61f536c3d1d3f5fbaeaa9eb08dbbdf53` | 244/244 PASS · 0 FAIL 시험 결과 JSON (카운터 전부 0, counter_provenance 4분류, r8_1_correction 5종 true, preserved_244_ids_preserved=true, test_ids_added=0, synthetic_only=true) |
| `bridge-01-r8-1/trace-consistency-check.json` | 758 | `c9e3fe102343a48341df1dbb0b52782d0bc1d6a8634b3dbacccf7b4771adf59d` | 추적 정합성 검사 (계획 244=결과 244=추적 244, preserved_238_ids_present, r8_new_ids_present, all_consistent=true) |

### 1.3 먼저 읽을 순서 (권장)

1. `bridge-01-r8-1/00-BRIDGE-01-R8.1-REPORT.md` — R8.1 종합 보고서 (`REB9-N01`·`OBS-01~03` 대응표·하위 사례 5종 표·기존 244 ID 보존·변경 고유 ID 8/무수정 236 집계·교정 전 반례 5/5·244/244·보존 870 0/0/0·`FINAL_870_POST_VALIDATION` 관측 구간 분리·`final_exit_success`·한계; 이 요청서 §5에 원문 그대로 수록)
2. `bridge-01-r8-1/pre-fix-counterexamples-r8-1.json` · `bridge-01-r8-1/synthetic-pipeline-trial.json` — 교정 전 반례 재현 5/5(R8 기준선 35파일/2,332,973B·34/34·aggregate `e838860d…08eefb` 일치, R7~R1 핀 해시 일치, R8 원본 무수정) · R8.1 합성 통합 파이프라인 1회 시험 요약·합성 증거·봉인 영수증·사후 재조회 수용 계약 상태
3. `bridge-01-r8-1/test-results.json` · `bridge-01-r8-1/test-log.txt` · `bridge-01-r8-1/requirements-trace.json` · `bridge-01-r8-1/trace-consistency-check.json` — 244/244 시험 결과·로그·추적표(요구 키 239개)·정합성 검사
4. `bridge-01-r8-1/bridge_ledger.py` — R8.1-A `_strict_record_field_equal()`(L144~167)·엄격 전 필드 비교식(L427~429)·`evaluate_final_acceptance_state()`(L262)·`evaluate_final_acceptance_for_acceptance()`(L446)·`FINAL_ACCEPTANCE_EVALUATOR_SCOPES`(L247)·`FINAL_ACCEPTANCE_RECORD_FIELDS`(L228)·`FINAL_ACCEPTANCE_RECORD_OPTIONAL_SHA_FIELDS`(L235)·`SEPARATE_RECORD_REQUIRED_MISSING`/`SEPARATE_RECORD_NOT_OBJECT`/`SEPARATE_RECORD_CONTENT_MISMATCH:<fields>`·`_classify_separate_lookup()`(L461)·`recover()`(L1343)·`verify_integrity()`(L1615)·`_read_separate_final_acceptance_row()`(L1604)
5. `bridge-01-r8-1/post_validate_r8_1.py` · `bridge-01-r8-1/post-validation.json` · `bridge-01-r8-1/finalize_r8_1_validation.py` · `bridge-01-r8-1/compare_r8_1_preservation.py` — R8.1-D `observation_interval` vs `prior_materials_confirmation` 분리 기록(L330~)·`_final_exit_decision()`(L231) 논리곱·`_required_prior_materials_status()`(L139) 9종·`return 0 if final_exit_success else 1`(L473)·870 대조·최종 870 `FINAL_870_POST_VALIDATION` 관측
6. `bridge-01-r8-1/emit_synthetic_trial_artifact.py` · `bridge-01-r8-1/run_bridge_r8_1_tests.py` · `bridge-01-r8-1/reproduce_r8_1_prefix_counterexamples.py` — R8.1-B 식별자 `EXEC-SYNTH-TRIAL-R8.1`/`SYNTH-TRIAL-APPROVAL-R8.1`(L45·L64)·`R8-FA-02` 하위 사례 5종·중첩·파이프라인·`recover()` 검증(L7723~)·`POST-01`·`R7-POST-01` 마커 검증·기대값 갱신·교정 전 반례 재현기
7. `bridge-01-r8-1/bridge_output_guard.py` · `bridge-01-r8-1/bridge_boundary.py` · `bridge-01-r8-1/bridge_dependency_manifest.py` · `bridge-01-r8-1/execution-input-manifest.json` — R8.1 경로·보호 목록(870), `guarded_replace_text()`(L915) `text.encode`(L988) < `os.open`(L991)·R7 활성 앵커(`WorkUnitAnchor` L175·`_ACTIVE_WORK_UNIT_ANCHOR` L204·`evaluate_work_unit_claim()` L231)·`FILE_OBJECT_CLEANUP_POLICY` 대안 A(L123)·`EXIT_CODE_CONTRACT`·`R2_WRITE_INCIDENT_RECORD`·R3/R4 정오표 유지, 의존성 매니페스트(schema `reb.r8_1.execution-input-manifest.1`, AST closure 9 + 명시 비-AST 3 = 관리 12파일 / 528,778B, CB-FINAL 3집합, `r8_1_correction_tool_set` 8파일 `TOOL_NOT_EXECUTION_INPUT`, `preserved_reference_sets` 에 `r8_deliverable_35` 추가)
8. `bridge-01-r8-1/capture_r8_1_preservation_snapshot.py` · `bridge-01-r8-1/build_execution_dependency_manifest.py` · `bridge-01-r8-1/final-validation.json` · `bridge-01-r8-1/preservation-before.json` · `bridge-01-r8-1/preservation-after.json` · `bridge-01-r8-1/preservation-comparison.json` · `bridge-01-r8-1/SHA256SUMS.txt` — 870 스냅샷·산출물 빌더·최종 검증(관측 전제 순서 검사 내장, `pending_after_this_file=true`)·보존 대조·원본 체크섬(34/34 OK)
9. `bridge-01-r8-1/bridge_approval.py` · `bridge-01-r8-1/bridge_command_pins.py` · `bridge-01-r8-1/bridge_evidence.py` · `bridge-01-r8-1/bridge_manifest_verify.py` · `bridge-01-r8-1/bridge_phase_evidence.py` · `bridge-01-r8-1/bridge_pipeline.py` · `bridge-01-r8-1/bridge_precheck_guard.py` · `bridge-01-r8-1/bridge_supervisor.py` · `bridge-01-r8-1/bridge_test_child.py` — R1/R2/R4/R6 코드 유지(8파일 R8·R8.1 무변경, 회귀 기준; `bridge_pipeline.py` 는 R8.1 경로 상수·sealed receipt record type 만 갱신)

> 참고: R8 기준선 35파일은 직전 게시물 `iaas-bridge-01-r8-pilot-018/`(커밋 `db93b6a28c9aee777521dbc3b3fc06d3cb98dc18`)의 `bridge-01-r8/`에, R7 기준선 35파일은 `iaas-bridge-01-r7-pilot-017/`(커밋 `9860f0dbe41194bc2f763f32340b2b53d5f85329`)의 `bridge-01-r7/`에, R6 기준선 35파일은 `iaas-bridge-01-r6-pilot-016/`(커밋 `1ab1a83d3ce99cc60be1da25980cbe36a8fd94a1`)의 `bridge-01-r6/`에, R5 기준선 37파일은 `iaas-bridge-01-r5-pilot-015/`(커밋 `b7bcbc0f35e047aa045d16ffeb8e8bb48d13fdfb`)의 `bridge-01-r5/`에, R4 기준선 35파일은 `iaas-bridge-01-r4-pilot-014/`(커밋 `a5ca83bafc0114a5dc1514fa08c642cdf176cada`)의 `bridge-01-r4/`에, R3 기준선 35파일은 `iaas-bridge-01-r3-pilot-013/`(커밋 `168c6ab607967c41d6028732e1d30f0ca11fcf72`)의 `bridge-01-r3/`에, R2 기준선 32파일은 `iaas-bridge-01-r2-pilot-012/`(커밋 `344143b46c63f3def206c5ed190008d0cd5a9b26`)의 `bridge-01-r2/`에, R1 기준선 28파일은 `iaas-bridge-01-r1-pilot-011/`(커밋 `16bcc23daa001e413aee335889c8159c67b05054`)의 `bridge-01-r1/`에 원본 그대로 공개되어 있습니다(raw URL 템플릿 `https://raw.githubusercontent.com/rhk103/DART-/<해당 커밋>/<폴더>/bridge-01-r{k}/<경로>`). 원본 `IAAS-REAL-EXECUTION-BRIDGE-01`(21파일)은 공개 게시되어 있지 않으며 초기 검토는 첨부 번들로 제출됐습니다. R8.1 폴더에는 R8.1 산출물 35파일만 있습니다. 이전 `iaas-*` 폴더는 무수정 보존입니다.

## 2. 재검토 체크리스트 (`IAAS-REAL-EXECUTION-BRIDGE-01-R8.1`)

아래 각 지적에 대해 **R8.1 교정이 결함 원인을 실제로 제거했는지**를 원문 코드·JSON·문서 기준으로 독립 확인해 주세요. 각 항목 판정은 `CLOSED` / `PARTIAL` / `OPEN` / `NOT_VERIFIED` 중 하나로 주세요.

### 2.1 Handover v14.9 신규 결함·관찰 4건 해소 확인 (`REB9-N01` Medium 유일 차단 · `REB9-OBS-01`·`REB9-OBS-02`·`REB9-OBS-03` Low)

| ID | 심각도 | v14.9 지적(요지) | R8.1 교정 위치 | 확인 포인트 (시험) |
|---|---|---|---|---|
| **REB9-N01** | Medium (유일 차단) | R8 전 필드 일치 계약에서 `cmp_fields` 는 양쪽 키 합집합이지만 `separate_record.get(f) != rec.get(f)` 비교는 **필드 부재와 명시적 null을 동일시**한다. `command_pin_sha256` 은 필수 키이지만 값은 nullable이므로 주 레코드에 null로 존재하고 별도 행에서 누락된 경우를 구분하지 못한다. 값이 null인 추가 키와 값 비교상 동일한 일부 숫자 자료형(`int` 11 vs `float` 11.0, `int` 1 vs `bool` True)도 엄격한 구조 일치와 차이가 있다. 키 존재·자료형·값을 구분하고 기존 `R8-FA-02` 하위 사례를 보강할 것을 권고한다. 정적 논리 반례이며 정상 trial에서 실제 발생한 것은 아니다 | R8.1-A · `bridge_ledger.py` | 신규 헬퍼 `_strict_record_field_equal(a, b)`(L144~167): `type(a) is type(b)` 강제 — `int`/`bool`/`float` 구분(`11 != 11.0`, `1 != True`); 중첩 `dict` 는 키 집합 일치(`set(a.keys()) != set(b.keys())` — 키 부재 vs 명시적 `None` 구분) 후 모든 값을 재귀 비교; 중첩 `list`/`tuple` 은 같은 구체 자료형·길이·원소별 재귀 비교; 그 외 같은 자료형에서 `a == b`. 비교식(L427~429): `diffs = [f for f in cmp_fields if (f not in rec) or (f not in separate_record) or not _strict_record_field_equal(rec[f], separate_record[f])]`. `REB8-N01` 수용 계약(`require_separate_record=True`)·기존 분류·필드(`SEPARATE_RECORD_CONTENT_MISMATCH:<fields>`, `record_field_diffs`, `separate_record_consistent`, `verified`) 유지 — 수용 소비자 3곳(`recover()` L1343·`verify_integrity()` L1615·`bridge_pipeline.evaluate_final_acceptance_post_state()` L77)에 자동 적용. docstring 11번 항목에 엄격 비교 계약 명시. **기존 `R8-FA-02`** 에 하위 사례 5종 추가(신규 ID 0): `nullable_required_field_missing_from_separate_record` → `verified=False`·`separate_record_consistent=False`·diff `command_pin_sha256`, `additional_null_valued_field` → 거절·diff `unexpected_null_field`, `explicit_null_present_in_both_records` → `verified=True`·`diffs=[]`, `strict_confirmation_event_seq_type_equality` → int 11 vs float 11.0 및 int 1 vs bool True 둘 다 거절·diff `confirmation_event_seq`, `normal_equal_record_acceptance_retained` → `verified=True`·`diffs=[]`; 중첩 재귀(`nested_equal_acceptance_retained`, `nested_int_vs_float_refused`, `nested_int_vs_bool_refused`, `nested_key_missing_refused`) 및 파이프라인 `strict_pipeline`(`verified=False`, diff `command_pin_sha256`)·`recover()` `strict_recover`(`completion_accepted=False`, `reason_code=SEPARATE_RECORD_CONTENT_MISMATCH`, `auto_rerun_allowed=False`, `approval_reuse_allowed=False`) 확인. `test-results.json` `r8_1_correction.r8_fa02_targeted_subcases` 5종 전부 `true`·`r8_fa02_targeted_subcases_all_ok=true`·`r8_fa02_strict_ok=true` |
| REB9-OBS-01 | Low(비차단) | R8 합성 시험 생성기와 실제 산출물에 `EXEC-SYNTH-TRIAL-R7`, `SYNTH-TRIAL-APPROVAL-R7` 및 일부 R7 설명이 남아 있다. R8 경로·신규 확정 필드·시각을 확인했으므로 정상 trial 자체를 무효 처리하지는 않았다. 다음 생성분에서 세대명 또는 고정 fixture 식별자 계약을 명확히 할 것을 권고한다 | R8.1-B · `emit_synthetic_trial_artifact.py`, `synthetic-pipeline-trial.json` | `emit_synthetic_trial_artifact.py`: 실행 ID `EXEC-SYNTH-TRIAL-R7` → **`EXEC-SYNTH-TRIAL-R8.1`**(L45), 승인 레코드 ID `SYNTH-TRIAL-APPROVAL-R7` → **`SYNTH-TRIAL-APPROVAL-R8.1`**(L64), `approval_reference`·`claim_boundary`·docstring 의 R7 문구 → R8.1. `synthetic-pipeline-trial.json` 재생성: `execution_id=EXEC-SYNTH-TRIAL-R8.1`, `synthetic_evidence.execution_id`/`approval_record_id`, `sealed_receipt.execution_id`/`approval_record_id` 모두 R8.1 식별자이며 **R7 문자열 0회**. 정상 완료(`COMPLETED`/`SYNTHETIC_VALIDATION_PASS`), 8상태·11사건, 영속 GO 8/8, 완료 전 검증 11/11, 최종 확정·별도 레코드 일치(`separate_record_required=true`·`separate_record_consistent=true`) 유지. R8 원본은 수정하지 않았음 |
| REB9-OBS-02 | Low(비차단) | R8 보고서 기대값·설명 변경 표에 등장하는 고유 기존 시험 ID는 9개이나 나머지 230개가 무수정이라는 서술이 있다. 설명과 구현 변경의 분류 기준이 다를 수 있으므로 중복 제거한 고유 ID 집계와 분류 기준을 명확히 하거나 불필요한 수량을 정정할 것을 권고한다. 기존 238 ID 유지 결과는 부정하지 않는다 | R8.1-C · `00-BRIDGE-01-R8.1-REPORT.md`, `test-results.json` | R8 보고서 정정: R8 §2 표의 고유 기존 시험 ID 9개(`OUT-09`, `OUT-15`, `R7-OWN-03`, `R7-FA-05`, `R7-POST-01`, `TR-04`, `OUT-01`, `POST-01`, `POST-05`)이므로 단순 차감은 `238 − 9 = 229` 가 맞고 R8 보고서의 "나머지 230개 무수정"은 산술 오기(잔여 **229개** 정확, 기존 238 ID 보존 결과에는 영향 없음). R8.1 변경 집계(중복 제거 기준): 실행·기대값 로직 변경 **5개**(`R8-FA-02`, `POST-01`, `OUT-15`, `POST-05`, `R7-POST-01`) · 설명만 갱신 **3개**(`TR-04`, `OUT-01`, `R7-POST-02`) · 두 범주 중첩 **5개** · **중복 제거 후 총 변경 ID = 8개** · **무수정 236개**(244 − 8). 제너레이션 토큰의 기계적 공통 치환(`BRIDGE_R8_DIR`→`BRIDGE_R8_1_DIR`, `post_validate_r8`→`post_validate_r8_1`, `r8_execution_dependency_set`→`r8_1_execution_dependency_set` 등)으로 함수 본문 식별자 문자열이 바뀐 시험 함수 36개는 논리·기대값·설명 변경 집계에 넣지 않았음(의미 변화 없음, 보고서 §2 명시) |
| REB9-OBS-03 | Low(비차단) | `post-validation.json` 은 `observation_interval` 에 선행 검증 자료 읽기를 포함한 것으로 설명하지만 `post_validate_r8.py` 는 스냅샷과 비교 직후 종료 시각을 기록하고 inventory 및 필수 선행 자료 확인은 그 이후에 수행한다. 약 0.588303초의 관측 범위 설명을 보호 대상 관측·대조 구간으로 한정하거나 선행 자료 검사 종료 시각을 별도 기록할 것을 권고한다 | R8.1-D · `post_validate_r8_1.py`, `post-validation.json` | `observation_interval`(L330~341) 은 **보호 대상 870엔트리 전수 재해시 스냅샷 캡처 + before 대조 구간만**으로 한정(`rule: REB9-OBS-03`, `scope: PROTECTED_TARGET_REHASH_AND_COMPARE_ONLY`, `excludes_prior_material_checks: true`, `started_at_kst 2026-12-30T22:51:02.702+09:00`, `ended_at_kst 2026-12-30T22:51:03.300+09:00`, 0.5981초) — `what_happened_in_interval` 도 이 구간만 설명하도록 정정. 신규 `prior_materials_confirmation`(L359~) 은 관측 구간 **이후**의 선행 산출물 inventory + 필수 선행 검증 자료 9종 존재·성공 확인 + 종료 결정 구간을 별도 시간 필드로 기록(`started_at_kst 22:51:03.303`, `ended_at_kst 22:51:03.306`, 0.003657초, `final_exit_decision_at_kst 2026-12-30T22:51:03.306+09:00`, `post_observation_phase_started_at_kst 2026-12-30T22:51:03.300+09:00`). `observation_time_fields_separation` 이 두 구간의 시작·종료 및 `final_exit_decision_at_kst` 를 필드별로 병기. 기존 `REB8-OBS-02` 논리곱(`all_identical` ∧ 관측 순서 ∧ 필수 선행 자료 9종)과 목록 유지(파일명만 `pre-fix-counterexamples-r8-1.json`, `00-BRIDGE-01-R8.1-REPORT.md` 로 갱신). 시험 `POST-01`·`R7-POST-01` 이 `REB9-OBS-03`·`prior_materials_confirmation`·`final_870_post_validation` 마커 검증 |

### 2.2 R8.1 교정 범위별 대응 (Astra Round 9 권고 기준)

| 범위 | 지적 | 구현/교정 파일 | 종료 조건 충족 근거 |
|---|---|---|---|
| R8.1-A | 엄격 전 필드 비교 계약 (`REB9-N01`) | `bridge_ledger.py`, `run_bridge_r8_1_tests.py` | `_strict_record_field_equal()`(L144~167) — `type(a) is type(b)`·중첩 dict 키 집합·재귀 list/tuple, 비교식 L427~429 키 존재 선확인, 기존 수용 계약·분류 유지(수용 소비자 3곳 자동 적용), `R8-FA-02` 하위 사례 5종 + 중첩 4종 + `strict_pipeline`·`strict_recover` |
| R8.1-B | 합성 시험 식별자 정정 (`REB9-OBS-01`) | `emit_synthetic_trial_artifact.py`, `synthetic-pipeline-trial.json` | `EXEC-SYNTH-TRIAL-R8.1`·`SYNTH-TRIAL-APPROVAL-R8.1`, R7 문자열 0회, 정상 완료·수용 계약 일치 유지 |
| R8.1-C | 변경 집계 정정·투명 공개 (`REB9-OBS-02`) | `00-BRIDGE-01-R8.1-REPORT.md`, `test-results.json` | R8 "230개" → 잔여 229개 정정, R8.1 고유 변경 8개(로직 5 + 설명 3, 중첩 5)·무수정 236개·기계 치환 36개 제외 기준 명시 |
| R8.1-D | 관측 구간 분리 (`REB9-OBS-03`) | `post_validate_r8_1.py`, `post-validation.json`, `run_bridge_r8_1_tests.py`, `finalize_r8_1_validation.py` | `observation_interval` = 보호 대상 재해시·대조만(`excludes_prior_material_checks=true`), `prior_materials_confirmation` = 선행 자료 확인·종료 결정 별도 시각, `observation_time_fields_separation`, `REB8-OBS-02` 논리곱 유지 |

### 2.3 교정 전(pre-fix) 반례 재현 확인 (`pre-fix-counterexamples-r8-1.json`)

R8 기준선 `/workspace/downloads/iaas-real-execution-bridge-01-r8/`(35파일, 2,332,973B, `SHA256SUMS.txt` **34/34 일치**·sha256 `cec5c1e1b67e073f6a78d7d90e0f1bc04b3aa5af2313fe176f8609f190ee5802`·aggregate `e838860d3f0164c0d035cac88b86fd21097f4c8104c6e165da9897563c08eefb` 일치·읽기 전용 import/열람, 1바이트도 변경 없음)와 R7 기준선(`34/34 일치`), R6 기준선(`34/34 일치`), R5 기준선(`36/36 일치`), R4 기준선(`34/34 일치`), R3 기준선(`34/34 일치`), R2 기준선(`31/31 일치`), R1 기준선(`27/27 일치`)에서 **5건 전부 재현**(`counterexample_count=5`, `defect_reproduced_count=5`, `all_defects_reproduced=true`, `all_pre_fix_defects_reproduced=true`, `r8_originals_untouched=true`, `prefix_temp_root_residue=0`, `generated_at_kst=2026-12-30T22:48:52+09:00`):

| 하위 사례 | R8 관찰값(교정 전) | R8.1 기대 |
|---|---|---|
| `nullable_required_field_missing_from_separate_record` | `verified=True` · `separate_record_consistent=True` · diffs `[]` (주 레코드 `command_pin_sha256=None`, 별도 행 키 부재) | 거절, diff `command_pin_sha256` |
| `additional_null_valued_field` | `verified=True` · `separate_record_consistent=True` · diffs `[]` (별도 행 추가 키 `unexpected_null_field: None`) | 거절, diff `unexpected_null_field` |
| `explicit_null_present_in_both_records` | `verified=True` · diffs `[]` (양쪽 키 존재 + 명시적 null) | 수용 유지 |
| `strict_confirmation_event_seq_type_equality` | int 11 vs float 11.0 → `verified=True`, int 1 vs bool True → `verified=True` | 둘 다 거절, diff `confirmation_event_seq` |
| `normal_equal_record_acceptance_retained` | `verified=True` · diffs `[]` | 수용 유지 |

교정 후 동일 입력은 `test-results.json`의 `R8-FA-02`(기존 ID)에서 위 5종 전부 기대대로 뒤집힘·유지됨을 확인해 주세요(`r8_1_correction` 요약과 시험 상세 결과).

### 2.4 합성 전용 통합 파이프라인 확인 (R8.1)

단일 흐름: **PRE-A 원문(승인 전) → 승인 원문(PRE-A digest) → 사전검사 → 합성 원장(REQUESTED→VALIDATED→AUTHORIZED→소비→dispatch) → Supervisor gate(PRE_GO_GATES_VERIFIED → SPAWN_GATE_CONFIRMED → GO → mark_running+GO_SENT → 원장 재조회 영속 검증) → 합성 자식 → 결과 캡처 → 증거 생성·디스크 재독해·재검증 → 독립 비교 → 봉인 영수증 → VERIFIED → 최종 사전검증 → COMPLETED → `confirm_final_acceptance()`(FINAL_ACCEPTANCE_CONFIRMED 행+이벤트 단일 트랜잭션) → 사후 재조회(`evaluate_final_acceptance_post_state()` 수용 계약 위임·`verified=true`·`failures=[]`·`separate_record_required=true`·`separate_lookup_state=SEPARATE_ROW_PRESENT`, `POST_COMMIT_REREAD_VERIFIED`)**.

- `synthetic-pipeline-trial.json`(독립 1회 시험): `execution_id=EXEC-SYNTH-TRIAL-R8.1`, `approval_record_id=SYNTH-TRIAL-APPROVAL-R8.1`(합성, 실제 발급 아님), `mode=SYNTHETIC_TEST`, `synthetic_only=true`, `real_execution=false`, `approval_issued=false`, `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `ledger_states=[REQUESTED, VALIDATED, AUTHORIZED, DISPATCH_MARKED, RUNNING, RESULT_CAPTURED, VERIFIED, COMPLETED]`, `pre_completion_verification.confirmed=true`, `final_acceptance_confirmed=true`, `final_acceptance_confirmation_recorded=true`, `final_acceptance_transaction_committed=true`, `final_acceptance_post_commit_reread_verified=true`, `final_acceptance_content_verified=true`, `final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_post_read_evaluation`: `verified=true`·`confirmed=true`·`failures=[]`·`failure_codes=[]`·`mismatch_reasons=[]`·`mismatch_reasons_is_list=true`·`separate_record_required=true`·`separate_record_present=true`·`separate_lookup_state=SEPARATE_ROW_PRESENT`·`separate_record_consistent=true`·`record_valid=true`·`execution_state_ok=true`·`record_execution_id_consistent=true`·`record_field_diffs=[]`, `final_acceptance_post_state.confirmed=true`(checks 4/4: `execution_row_binding`, `completion_event_sealed_receipt_recorded`, `sealed_receipt_matches_completion_event`, `confirmation_event_seq_bound`), `ledger_events` 11개(`APPROVAL_CONSUMED`…`EXECUTION_COMPLETED`, **`FINAL_ACCEPTANCE_CONFIRMED`**), `final_acceptance_record`(`execution_id=EXEC-SYNTH-TRIAL-R8.1`, `confirmation_event_seq=11`, `confirmed_at_utc=2026-12-30T13:49:03.886430Z`, `evidence_sha256=adf0ef64eefa906366d757bb80ff00bac6091006c693f567a002f74b18e7add9`, `result_sha256=e7f2df0e53a133fe4ad4c2e5cf9ff9e73ae8da894ba0eee5be6ff7addfa9e630`, `sealed_receipt_sha256=15f400be42bb2287d2962a321f50211d7197098082e554048956082951efdb84`, `command_pin_sha256=9834105e6620e168a8ea9d31b46c58fbd63d04a55b366f52294ce06332a3b95f`, `approval_sha256=09911fc11f2097d64ab93167b57259a2afe823fc1668ca9581b82d241c651841`), `supervisor_result.go_persistent_verification.ok=true`, `auto_rerun_allowed=false`, `approval_reuse_allowed=false`, 증거 `final_trust_verdict=PASS`, `generated_equals_disk_bytes=true`, `disk_evidence_revalidated=true`, 독립 비교 `all_match`; 증거 11,480B·결과 138B·PRE-A sha256 `35c0e7af8de2335a6932d098775a884b8bc421975533aa62f824c40886799e11`; **R7 문자열 0회**.
- R8.1 교정 경로 확인: 엄격 필드 비교 하위 사례 5종·중첩 재귀·파이프라인·`recover()` 거절(`R8-FA-02`) / 합성 시험 식별자 R8.1(`synthetic-pipeline-trial.json`) / 관측 구간 분리 마커(`POST-01`·`R7-POST-01`).
- `run_real_execution_request()` — `REAL_EXECUTION_LAYER_READY=False` 모듈 상수로 **영구 BLOCKED**, 실제 실행 0(`RI-01`). 실제 dispatch 허용값 생성 0건.

### 2.5 핵심 검토 항목 10가지 (`focus_reviews`)

회신 JSON의 `focus_reviews` 객체에 아래 **10개 키**로 각각 `{verdict, summary, evidence_ref}`를 적어 주세요.

| 키 | 검토 대상 | 확인 요청 사항 |
|---|---|---|
| `strict_record_field_equality_review` | R8.1-A · `REB9-N01` | `bridge_ledger._strict_record_field_equal(a, b)`(L144~167) `type(a) is type(b)`·중첩 `dict` 키 집합·재귀 `list`/`tuple`; 비교식(L427~429) `(f not in rec) or (f not in separate_record) or not _strict_record_field_equal(...)`; `evaluate_final_acceptance_state()`(L262)·`evaluate_final_acceptance_for_acceptance()`(L446) 수용 계약·`SEPARATE_RECORD_CONTENT_MISMATCH:<fields>` 분류 유지·수용 소비자 3곳 자동 적용 확인 |
| `r8_fa02_subcase_coverage_review` | R8.1-A · `R8-FA-02` | 기존 ID 유지(신규 ID 0), 하위 사례 5종 결과·중첩 4종·`strict_pipeline`·`strict_recover` 결과, `test-results.json` `r8_1_correction` 5종 전부 true·`r8_fa02_strict_ok=true` |
| `synthetic_trial_identifier_review` | R8.1-B · `REB9-OBS-01` | `emit_synthetic_trial_artifact.py` L45·L64 `EXEC-SYNTH-TRIAL-R8.1`·`SYNTH-TRIAL-APPROVAL-R8.1`, `synthetic-pipeline-trial.json` R7 문자열 0회·식별자 일치·정상 완료 유지·R8 원본 무수정 |
| `change_count_transparency_review` | R8.1-C · `REB9-OBS-02` | R8 "230개" → 229개 정정, R8.1 고유 변경 8개(로직 5 `R8-FA-02`·`POST-01`·`OUT-15`·`POST-05`·`R7-POST-01` / 설명 3 `TR-04`·`OUT-01`·`R7-POST-02` / 중첩 5)·무수정 236개·기계 치환 36개 제외 기준, 보고서 §2 표 |
| `observation_interval_separation_review` | R8.1-D · `REB9-OBS-03` | `post_validate_r8_1.py` `observation_interval`(L330~341) `PROTECTED_TARGET_REHASH_AND_COMPARE_ONLY`·`excludes_prior_material_checks=true`·22:51:02.702~22:51:03.300 KST; `prior_materials_confirmation`(L359~) 22:51:03.303~22:51:03.306 KST·`final_exit_decision_at_kst 22:51:03.306`·`post_observation_phase_started_at_kst 22:51:03.300`; `observation_time_fields_separation`; `REB8-OBS-02` 논리곱·필수 자료 9종 유지; 시험 `POST-01`·`R7-POST-01` 마커 |
| `prior_separate_record_contract_retention_review` | R8 불변 계약 유지 | `require_separate_record=True` 수용 계약·단독 평가 범위 분리·`SEPARATE_RECORD_REQUIRED_MISSING`/`NOT_OBJECT`/`CONTENT_MISMATCH:<fields>`·조회 상태 5종·`_classify_separate_lookup()`(L461)·`_read_separate_final_acceptance_row()`(L1604)·파이프라인 fault 3종·`R8_POST_CONFIRM_FAULTS` 9종(L177)·`recover()` 비객체 구조화 응답·`R7-FA-05` 실제 `verify_integrity()` 호출 유지 |
| `prior_invariant_retention_review` | R7·R8 정책 유지 | `guarded_replace_text()`(L915) `text.encode`(L988) < `os.open`(L991)·단일 `try/finally`; `REB7-N01` 활성 앵커(`WorkUnitAnchor` L175·`_ACTIVE_WORK_UNIT_ANCHOR` L204·`activation_token`·`evaluate_work_unit_claim()` L231); `REB7-N02` 대안 A(`FILE_OBJECT_CLEANUP_POLICY` L123, `delete_mechanism=NONE — NO_RENAME_NO_UNLINK_NO_CHMOD`); 종료 코드 `0/2/78`; R3 시작 시각 정오표·R4 N06 정오표; R8 기대값 갱신 공개(`OUT-09` rc 1 등) 유지 |
| `synthetic_pipeline_r8_1_review` | R8.1 · `synthetic-pipeline-trial.json` | `execution_id=EXEC-SYNTH-TRIAL-R8.1`·`final_state=COMPLETED`·8상태·11사건·`FINAL_ACCEPTANCE_CONFIRMED` seq 11·수용 계약 사후 재조회(`separate_record_required=true`·`SEPARATE_ROW_PRESENT`·`separate_record_consistent=true`·`record_field_diffs=[]`)·`POST_COMMIT_REREAD_VERIFIED`·영속 GO·`auto_rerun_allowed=false`·`approval_reuse_allowed=false`·해시·`final_trust_verdict=PASS` |
| `preservation_870_and_incident_record_review` | 870 보존·사고 기록·경계 | `preservation-comparison.json` **870엔트리 / 42,368,874B** `changed/missing/added=0/0/0`(시험 구간 22:47:38~22:48:59 KST 81.0초, 기존 598 + R1 28 + R2 32 + R3 35 + R4 35 + R5 37 + R6 35 + R7 35 + R8 35), `post-validation.json` `FINAL_870_POST_VALIDATION`(관측 22:51:02.702~22:51:03.300 KST, 선행 자료 확인 22:51:03.303~22:51:03.306, `observation_started_after_last_other_artifact=true`, `required_prior_validation_materials_ok=true`, `final_exit_success=true` rc 0), `final-validation.json` `all_valid=true`·`issues=[]`, 08:49 KST 사고 기록 보존 + R3~R8.1 신규 사고 0건, R3·R4 정오표 유지, `d03_isolated`·663건 `NOT_RUN`·`approval_issued=false` |
| `regression_and_trace_consistency_review` | 시험 244·추적·변경 집계 | `test-results.json` **244/244 PASS / 0 FAIL**, `preserved_238_ids_preserved=true`·`r8_1_preserved_244_ids_preserved=true`·`r8_1_correction.test_ids_added=0`, `trace-consistency-check.json` `all_consistent=true`, `requirements-trace.json` 요구 키 239개(`REB9-N01`·`REB9-OBS-03` 포함), `r8_new_tests_total=6`·`r8_post_confirm_faults_total=9`, 카운터 출처 4분류 |

### 2.6 시험 매트릭스 확인 포인트 (244/244)

- `test-results.json`(schema `reb.r8_1.test-results.1`): **총 244 / PASS 244 / FAIL 0**, `all_pass=true`, `r8_1_preserved_244_ids_preserved=true`, `registered_ids_match_plan=true`, `r8_new_tests_total=6`, `r8_post_confirm_faults_total=9`, `r8_1_correction.finding=REB9-N01`·`test_ids_added=0`·`r8_fa02_targeted_subcases` 5종 `true`·`r8_fa02_targeted_subcases_all_ok=true`·`r8_fa02_strict_ok=true`, 시험 구간 `2026-12-30T22:47:45+09:00 ~ 2026-12-30T22:48:44+09:00`.
- 레거시 66개 식별자 유지: `A-01~06` 6건 · `B-01~13` 13건 · `C-01~12` 12건 · `D-01~14` 14건 · `F-01~07` 7건 · `G-01~08` 8건 · `R-01~05` 5건 · `Z-01` 1건.
- R1 신규 36개: RE-01~06(6) · RB-01~06(6) · RC-01~06(6) · RF-01~08(8) · RI-01~10(10).
- R2 신규 28개: AP-01~08(8) · SG-01~08(8) · EV-01~08(8) · TR-01~04(4).
- R3 신규 34개: OUT-01~06(6) · PA-01~05(5) · TS-01~03(3) · GO-01~05(5) · FT-01~06(6) · REC-01~04(4) · DEP-01~03(3) · POST-01~02(2).
- R4 신규 26개: PA-06~10(5) · TS-04~06(3) · FT-07~12(6) · CF-01~04(4) · AR-01~03(3) · OUT-07~10(4) · POST-03(1).
- R5 신규 14개: OUT-11~15(5) · TS-07~10(4) · FT-13~15(3) · POST-04~05(2).
- R6 신규 17개: `R6-OWN-01~05`(5) · `R6-CLN-01~03`(3) · `R6-FA-01~05`(5) · `R6-REC-01~03`(3) · `R6-SEQ-01`(1).
- R7 신규 17개: `R7-OWN-01~04`(4) · `R7-CLN-01~06`(6) · `R7-FA-01~05`(5) · `R7-POST-01~02`(2).
- R8 신규 6개: `R8-FA-01~03`(3) · `R8-REC-01`(1) · `R8-OWN-01`(1) · `R8-POST-01`(1). **R8.1 신규 ID 0개 — 기존 244개 ID 전원 보존.**
- R8.1에서 갱신한 고유 시험 ID **8개**: 실행·기대값 로직 변경 5개(`R8-FA-02` — `REB9-N01` 하위 사례 5종·중첩·파이프라인·`recover()`, reqs `REB9-N01` 추가 / `POST-01` — `final_870_post_validation`·`REB9-OBS-03` 마커 / `OUT-15` — R8 기준선 보호(37→R8 35파일 SHA 34/34, 870엔트리 루트)·작업단위 R8.1 / `POST-05` — R8.1/870 기준 / `R7-POST-01` — `FINAL_870_POST_VALIDATION`·`REB9-OBS-03` 마커) · 설명만 갱신 3개(`TR-04`, `OUT-01`, `R7-POST-02`) · 중첩 5개 · **무수정 236개**(244−8). 기계적 토큰 치환으로 함수 본문 식별자 문자열만 바뀐 시험 함수 36개는 논리 변경 집계에서 제외.
- 시험 카운터: `real_approval_issued=0`, `real_product_execution_count=0`, `real_pre_a_measurement_count=0`, `l3_applied_count=0`, `original_chmod_count=0`, `network_calls=0`, `synthetic_only=true`, `synthetic_temp_root_cleanup_remaining=0`(출처 4분류: `CODE_PATH_BLOCKED` 4·`MEASURED` 4·`DECLARED` 1·`UNOBSERVED` 1, `audit_measured.socket_connect_calls=0`·`chmod_calls=0`·`chmod_protected_calls=0`).
- `trace-consistency-check.json`: `plan_equals_results=true`, `results_equals_trace=true`, `expected_total=244`, `results_total=244`, `legacy_66_ids_present=true`·`legacy_102_ids_present=true`·`preserved_130/164/190/204/221/238_ids_present=true`·`r5_new_ids_present=true`·`r6_new_ids_present=true`·`r7_new_ids_present=true`·`r8_new_ids_present=true`, `required_requirement_keys_present=true`, `missing_requirement_keys=[]`, `result_failed_ids=[]`, `all_consistent=true`.
- `requirements-trace.json`: 요구 키 **239개**(R8의 237 + `REB9-N01`(`R8-FA-02`) + `REB9-OBS-03`(`POST-01`)), 시험 244건 전원 `all_pass=true`.
- `test-log.txt`: 시험별 PASS/FAIL 로그(32,888B, 시작 헤더 1 + 시험 244).
- `r8_post_confirm_faults` 9종: `FINAL_ACCEPTANCE_POST_CONFIRM_RECORD_PRESENT_FALSE` · `…MISMATCH_REASONS_MALFORMED` · `…REASON_ABNORMAL` · `…STATE_NOT_COMPLETED` · `…RECORD_STRUCTURE_BAD` · `…SEPARATE_ROW_MISMATCH` · `…SEPARATE_ROW_ABSENT` · `…SEPARATE_ROW_FORMAT` · `…DUMP_UNAVAILABLE`.

### 2.7 경계·미확인·정직 표기 확인

- `approval_issued: false` / `REAL_EXECUTION_LAYER_READY=False` / `REAL_EXECUTION_LAYER=NOT_READY` / `PRE_A=NOT_RUN` / `EXECUTION=BLOCKED` — 어떤 R8.1 산출물도 실제 실행 승인·실제 실행 권한이 아님을 확인해 주세요.
- 실제 제품 `663건` = **`NOT_RUN`(0회)**, `ELR1-F07-G1~G5`·`TR-GATE-01~05` = `UNCONFIRMED`(0/5) 상태가 유지되는지 확인해 주세요.
- 운영용 HK 승인 채널 진본성 검증 수단 미연결(`UnconnectedAuthenticityPlugin` 기본 fail-closed) — `ALLOW_REAL_DISPATCH` 생성 0건·`approval_issued=false`가 유지되는지 확인해 주세요.
- `d03_isolated: true`, `d03_mixed: false`, `/workspace/dart` 무변경, 실제 제품 실행 0, 외부 발송·AI 호출 0건, 추가 비용 `$0`.
- **투명 기재 ①(08:49 KST 사고 이력 유지 + R3/R4/R5/R6/R7/R8/R8.1 신규 사고 0건)**: 2026-12-30 08:49 KST R2 초기 시험 실행기가 R1 폴더 4파일을 덮어쓴 사고를 삭제·축소하지 않고 `bridge_output_guard.R2_WRITE_INCIDENT_RECORD`(R8.1 `bridge_output_guard.py` 유지)와 보고서·매니페스트·이 요청서에 그대로 기록했습니다. R8.1 시험·산출물 생성 중 신규 쓰기 사고는 0건이며, 870엔트리 `changed/missing/added = 0/0/0` 으로 입증됩니다. 보호 대상 `--output-root` 로 하위 프로세스 실행 시 rc 78(POLICY_DENIED), `bridge_output_guard.py` sha256 `d74bc715b850c21defd0db2048c0ad037107d33a6419bbe1273af4642d085961`.
- **투명 기재 ②(R3 시작 시각 정오표)**: R3 보고서의 시험 시작 시각 13:01:15 KST는 오기이며, 원시 기록(`test-results.json` `started_at_kst` `2026-12-30T13:01:11+09:00`, `test-log.txt` 첫 줄 `13:01:11.408`) 기준 **13:01:11 KST** 가 정확합니다. R3 원본은 수정하지 않았고 R4 보고서 §8·`R3_START_TIME_ERRATA`·R5·R6·R7·R8·R8.1에서 유지합니다.
- **투명 기재 ③(R4 N06 계측 필드 정오표)**: R4 `pre-fix-counterexamples-r4.json` 원본은 **수정하지 않았고**(sha256 `e219824b2123d5955f13a9c9031a3c7af455b840221483c1f42c7982aa41606d`), R5 신규 기록 `r4-counterexample-field-errata.json`·`R4_N06_COUNTEREXAMPLE_FIELD_ERRATA`·보고서 §8에 정오표를 유지합니다. `observation.uncertainty_transition_failed=false` 가 실제로 측정한 것은 `FAILURE_STRING_EXPOSED_IN_RETURNED_SUMMARY` 였습니다.
- **투명 기재 ④(종료 코드 계약 0/2/78)**: rc 0=OK, rc 2=CLI_USAGE_ERROR(argparse 필수 인자 누락 — 검사·쓰기 전), rc 78=POLICY_DENIED(보호/비허용/위험 대상 — guard 거부)로 의미를 구분해 `EXIT_CODE_CONTRACT` 에 유지합니다. `post_validate_r8_1.py` 는 `REB8-OBS-02` 논리곱 실패 시 rc 1 을 반환합니다(`return 0 if final_exit_success else 1`, L473).
- **투명 기재 ⑤(870 관측 구간·최종 관측·OBS-03 분리)**: `preservation-comparison.json` 의 대조는 `22:47:38~22:48:59 KST`(81.0초) 시험 구간 전후 두 시점 관측이며, `post-validation.json` 은 모든 R8.1 산출물 생성 후 별도 마지막 단계의 `FINAL_870_POST_VALIDATION` 관측입니다. `observation_interval` 은 보호 대상 재해시·대조 구간만(`22:51:02.702~22:51:03.300 KST`, 0.5981초, `excludes_prior_material_checks=true`), 선행 산출물 inventory·필수 선행 검증 자료 9종 확인·종료 결정은 관측 구간 이후 `prior_materials_confirmation`(`22:51:03.303~22:51:03.306 KST`, `final_exit_decision_at_kst=22:51:03.306`)에 분리 기록했습니다. 종료 성공은 `all_identical ∧ observation_started_after_last_other_artifact ∧ required_prior_validation_materials_ok` 논리곱으로 결정해 `final_exit_success=true`·`exit_code=0` 입니다.
- **투명 기재 ⑥(변경 집계·기대값·설명 재검토)**: R8.1 은 기존 244개 ID 전원을 유지했고, 변경 고유 ID 8개(`R8-FA-02`·`POST-01`·`OUT-15`·`POST-05`·`R7-POST-01`·`TR-04`·`OUT-01`·`R7-POST-02`)·무수정 236개로 집계했으며, R8 보고서의 "나머지 230개" 서술은 229개로 정정했습니다. R8 시점 기대값·설명 갱신(`OUT-09` rc 1, `OUT-15`, `R7-OWN-03`, `R7-FA-05`, `R7-POST-01`, `TR-04`·`OUT-01`·`POST-01`·`POST-05`)도 그대로 공개합니다.
- **투명 기재 ⑦(카운터 출처)**: 0 카운터는 일괄 선언값이 아니라 4분류(`MEASURED`/`CODE_PATH_BLOCKED`/`DECLARED`/`UNOBSERVED`)로 출처를 표기합니다.
- **투명 기재 ⑧(R7 정책 유지)**: R7의 불확실 잔존 자동 삭제 포기·보존·보고 fail-safe(`prefer_preserve_and_report_over_unproven_automatic_deletion=true`, `delete_mechanism=NONE — NO_RENAME_NO_UNLINK_NO_CHMOD`, `PRESERVED_UNCERTAIN`/`DELETE_NOT_ATTEMPTED`, 읽기 전용 `lstat` 관찰, `classify_cleanup_status()` 5상태)와 R7 활성 작업 단위 앵커(`WorkUnitAnchor`, `_ACTIVE_WORK_UNIT_ANCHOR`, `activation_token`, `evaluate_work_unit_claim()` CLAIM ONLY)를 R8.1에서 그대로 유지했습니다.
- **투명 기재 ⑨(평가기 단독 범위 잔존)**: `evaluate_final_acceptance_state(..., require_separate_record=False)` 는 순수 평가 범위로 남아 있으며 별도 행 없는 상태에서 `verified=True` 를 반환할 수 있습니다. 이는 감사 수용 판정이 아니며 수용 소비자(`recover()`·`verify_integrity()`·파이프라인 사후 재조회)는 모두 `evaluate_final_acceptance_for_acceptance()` 를 사용합니다.
- **투명 기재 ⑩(교정 범위 외 변경 표기)**: R8.1 패키지의 35파일 중 R8과 동일한 파일 8개(무변경: `bridge_approval.py`, `bridge_command_pins.py`, `bridge_evidence.py`, `bridge_manifest_verify.py`, `bridge_phase_evidence.py`, `bridge_precheck_guard.py`, `bridge_supervisor.py`, `bridge_test_child.py`), R8.1 스크립트로 치환된 8파일(`capture/compare/post_validate/finalize/reproduce/run_*_r8_1*`, `pre-fix-counterexamples-r8-1.json`, `00-BRIDGE-01-R8.1-REPORT.md`), 경로·대상 갱신 19파일. R8 폴더는 원본 무수정입니다.

## 3. 제출 사실 요약 (검증 대상 진술)

아래 수치는 이번 R8.1 제출물이 주장하는 값이며, 독립 검토 대상입니다.

- **교정 범위**: `REB9-N01`(R8.1-A — 엄격 전 필드 비교: 키 존재 + 자료형 + 값, 중첩 재귀) / `REB9-OBS-01`(R8.1-B — 합성 시험 식별자 R8.1 정정) / `REB9-OBS-02`(R8.1-C — 고유 변경 ID 집계 8/무수정 236·R8 230→229 정정) / `REB9-OBS-03`(R8.1-D — `observation_interval` vs `prior_materials_confirmation` 분리).
- **교정 전 반례 재현**: **5/5 재현** (`pre-fix-counterexamples-r8-1.json`, 4,865B; R8 35파일 `SHA256SUMS.txt` 34/34 일치·무변경·aggregate `e838860d3f0164c0d035cac88b86fd21097f4c8104c6e165da9897563c08eefb`; R7~R1 핀 해시 일치).
- **교정 후 전체 시험**: **244/244 PASS · 0 FAIL** (`test-results.json`, 279,813B; `test-log.txt`, 32,888B), 기존 244 ID 전원 보존·신규 0, `R8-FA-02` 하위 사례 5종 전부 true, 시험 카운터 전부 0(출처 4분류), `synthetic_only=true`.
- **요구 추적**: `requirements-trace.json`(52,214B) 요구 키 239개, 시험 244건 전원 `all_pass=true`; `trace-consistency-check.json`(758B) `all_consistent=true`(계획 244 = 결과 244 = 추적 244).
- **합성 통합 파이프라인 1회 시험**: `synthetic-pipeline-trial.json`(47,709B) — `mode=SYNTHETIC_TEST`, `synthetic_only=true`, `real_execution=false`, `approval_issued=false`, `execution_id=EXEC-SYNTH-TRIAL-R8.1`, `approval_record_id=SYNTH-TRIAL-APPROVAL-R8.1`, `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, 8상태·11사건 마지막 `FINAL_ACCEPTANCE_CONFIRMED`(seq 11), `confirmed_at_utc=2026-12-30T13:49:03.886430Z`, `final_acceptance_post_read_evaluation.verified=true`·`failures=[]`·`separate_record_required=true`·`separate_record_present=true`·`separate_lookup_state=SEPARATE_ROW_PRESENT`·`separate_record_consistent=true`·`record_field_diffs=[]`, `final_acceptance_post_state.confirmed=true`(checks 4/4), `go_persistent_verification.ok=true`, `auto_rerun_allowed=false`, `approval_reuse_allowed=false`, 증거 sha256 `adf0ef64eefa906366d757bb80ff00bac6091006c693f567a002f74b18e7add9`(11,480B), 결과 sha256 `e7f2df0e53a133fe4ad4c2e5cf9ff9e73ae8da894ba0eee5be6ff7addfa9e630`(138B), 봉인 영수증 sha256 `15f400be42bb2287d2962a321f50211d7197098082e554048956082951efdb84`, command pin `9834105e6620e168a8ea9d31b46c58fbd63d04a55b366f52294ce06332a3b95f`, 승인 sha256 `09911fc11f2097d64ab93167b57259a2afe823fc1668ca9581b82d241c651841`, PRE-A `35c0e7af8de2335a6932d098775a884b8bc421975533aa62f824c40886799e11`, `final_trust_verdict=PASS`, 독립 비교 `all_match`, **R7 문자열 0회**.
- **보존 검증(870엔트리)**: `preservation-comparison.json`(13,642B) — 기존 598(27,956,627B) + R1 28(1,098,989B) + R2 32(1,403,369B) + R3 35(1,616,811B) + R4 35(1,782,078B) + R5 37(1,908,761B) + R6 35(2,059,765B) + R7 35(2,209,501B) + **R8 35(2,332,973B)** = **870엔트리 / 42,368,874B**, `changed/missing/added = 0/0/0`(before 22:47:38 ~ after 22:48:59 KST, 81.0초), `r8_35_identical=true`, `r8_sha256sums` 34/34 일치. `post-validation.json`(21,433B): `FINAL_870_POST_VALIDATION` — `observation_interval` 22:51:02.702~22:51:03.300 KST(0.5981초, `scope=PROTECTED_TARGET_REHASH_AND_COMPARE_ONLY`, `excludes_prior_material_checks=true`), `prior_materials_confirmation` 22:51:03.303~22:51:03.306 KST(0.003657초, `final_exit_decision_at_kst=22:51:03.306`), 마지막 선행 산출물 `final-validation.json`(mtime 22:50:59.314 KST)·선행 산출물 33개, `observation_started_after_last_other_artifact=true`, `required_prior_validation_materials_ok=true`(9종), `all_identical=true`, `final_exit_success=true`, rc 0.
- **출력 루트 강제 가드**: `bridge_output_guard.py`(62,897B, sha256 `d74bc715b850c21defd0db2048c0ad037107d33a6419bbe1273af4642d085961`) — `--output-root` 필수, 허용 루트 2곳(`/workspace/downloads/iaas-real-execution-bridge-01-r8-1`, `/workspace/.tmp/iaas_bridge_01_r8_1`), `WORK_UNIT_ID=IAAS-REAL-EXECUTION-BRIDGE-01-R8.1`, 배타 생성 `guarded_create_text`(O_EXCL+신원 검증), R7 활성 앵커·대안 A·`R2_WRITE_INCIDENT_RECORD`·R3/R4 정오표·`EXIT_CODE_CONTRACT` 유지.
- **실행 의존성 매니페스트**: `execution-input-manifest.json`(27,767B, sha256 `76c93415aad06c36997d5f541c2bef086e7bd426f7a6bcbfc121c8fa5e7f06c9`) — schema `reb.r8_1.execution-input-manifest.1`, `r8_1_execution_dependency_set` AST 9 + 명시 3 = **12파일 / 528,778B**, `cb_final_pin_sets` 3집합(`new_frozen_scope_approved=false`), `r8_1_correction_tool_set` 8파일 `TOOL_NOT_EXECUTION_INPUT`, `preserved_reference_sets` 에 `r8_deliverable_35` 추가, `self_verification_on_build.ok=true`.
- **최종 검증**: `final-validation.json`(20,468B, sha256 `e6c00c543728d7bb4a787af8baee0f9554d8560f8e964af86dfb7fed15606a8e`) — `all_valid=true`, `issues=[]`, 전 파일 UTF-8 텍스트(32파일 2,336,342B — 최종 검증·체크섬 생성 전 기준), 임시 잔존 0, 시험 244/244, 원본 bridge-01 20/20·R1 27/27·R2 31/31·R3 34/34·R4 34/34·R5 36/36·R6 34/34·R7 34/34·**R8 34/34(35파일)**, `final_post_validation_step.pending_after_this_file=true`.
- **원본 체크섬**: `bridge-01-r8-1/SHA256SUMS.txt` 34항목 `sha256sum -c` **34/34 OK**(sha256 `d1376867c492c396b99138dcf0fe6724d6fc98f2f042ecc5f6919501e2096294`), 자기 제외 비순환.
- **경계**: `d03_isolated=true`, `d03_mixed=false`, `/workspace/dart` HEAD 무변경, 실제 제품 663건 0회, 외부 발송·AI 호출 0건, 추가 비용 `$0`.

## 4. 제한·경계

- **승인 발급·승인 주장 금지**: `approval_issued`는 항상 `false`입니다. `00-CASE-MANIFEST.json`의 `approval_issued`도 `false`이며, 이 폴더의 어떤 파일도 실제 실행 승인이 아닙니다.
- **실제 제품 663건(및 일부) 실행 0회**: R8.1의 모든 시험은 **합성 검증 + 정적 검증**이며 실제 제품 경로·실 사용자 데이터·실 도메인에 접촉하지 않았습니다.
- **실제 실행 경로 영구 차단**: `run_real_execution_request()`는 `REAL_EXECUTION_LAYER_READY=False` 모듈 상수로 `REAL_EXECUTION_LAYER_NOT_READY` 차단합니다. 운영용 HK 승인 채널 진본성 검증 수단은 `UnconnectedAuthenticityPlugin` 기본 fail-closed이며 실제 `ALLOW_REAL_DISPATCH` 생성 0건입니다.
- **실제 경로 승인 미완(`PENDING_HK`)**: EXEC-PRE-R1 제안 경로와 브릿지 승인 슬롯 루트는 승인 전이며 아무것도 생성되지 않았습니다.
- **실제 후보 4종의 `BOUNDED_FILE_WRITE` 상한**: HK가 승인 리소스 한도에서 확정해야 하며 현재는 합성 시험 값(64KiB)만 사용했습니다.
- **교정 전 반례 5건과 244개 시험은 제출자(합성·정적) 실행 기록**이며 Astra 독립 재실행 결과가 아닙니다.
- **보존 검증 범위**: 관측 시점(22:47:38~22:48:59 KST 시험 구간 및 22:51:02.702~22:51:03.300 KST 별도 마지막 관측) 파일별 SHA-256 동일성과 기존 기록 핀 일치이며, 전 작업 기간 연속 무변경 보증은 아닙니다. 870엔트리 / 42,368,874B는 중복 미제거 관리 집계이며 신규 동결 범위 확정이 아닙니다.
- **08:49 KST 사고 기록 보존**: R1 폴더 4파일 덮어쓰기 이력과 즉시 바이트 복원(R1 `SHA256SUMS` 27/27 OK)을 `R2_WRITE_INCIDENT_RECORD`·보고서·매니페스트·이 요청서에 그대로 유지했습니다. R3·R4·R5·R6·R7·R8·R8.1 신규 사고 0건입니다.
- **R3 시작 시각 정오표**: R3 원본은 수정하지 않았고, R3 보고서 13:01:15 KST는 오기이며 원시 기록 기준 13:01:11 KST가 정확합니다(R4 보고서 §8·`R3_START_TIME_ERRATA`·R5·R6·R7·R8·R8.1에서 유지).
- **R4 N06 계측 필드 정오표**: R4 원본은 수정하지 않았고, R5 신규 기록 `r4-counterexample-field-errata.json`·상수·보고서 §8을 R8.1에서도 유지합니다.
- **원본 bridge-01 21파일 참조**: 원본 `IAAS-REAL-EXECUTION-BRIDGE-01` 21파일은 공개 게시되어 있지 않습니다. R8 기준선 35파일은 `iaas-bridge-01-r8-pilot-018/`(커밋 `db93b6a28c9aee777521dbc3b3fc06d3cb98dc18`)의 `bridge-01-r8/`에, R7~R1 기준선은 위 §1.3 참고의 각 게시물에 원본 그대로 공개되어 있습니다.
- **GitHub 본문 접근 차단 시**: 이 문서·보고서 본문을 raw URL로 읽지 못하면 HK가 게시본 38파일 전체를 담은 **단일 원문 번들**(`all38.zip`, 게시 파일과 바이트 동일)로 병행 전달합니다.
- 회신은 hk가 Pickle 채팅에 원문 그대로 붙여넣어 전달합니다. 본문 보고서 + 맨 끝 JSON 블록을 한 덩어리로 그대로 주세요.
- 이 게시물은 **IAAS 전용**입니다(`d03_isolated: true`, `d03_mixed: false`, `D-03` 폴더·파일 무접촉).

---

## 5. 상세 보고서 본문 원문 (`bridge-01-r8-1/00-BRIDGE-01-R8.1-REPORT.md` 바이트 그대로)

# IAAS-REAL-EXECUTION-BRIDGE-01-R8.1 — 비교 계약 최소 교정·통합시험 보고서

- 대상: Astra Round 9 독립 기술 재검토(`IAAS-BRIDGE-01-R8-PILOT-018-R9`, Handover v14.9, 판정 `FAIL — SINGLE COMPARISON CONTRACT CORRECTION REQUIRED`)의 **유일한 차단 지적 `REB9-N01`(Medium)** + 비차단 관측 3건(**`REB9-OBS-01` · `REB9-OBS-02` · `REB9-OBS-03`**, Low)
- 작업 단위: `IAAS-REAL-EXECUTION-BRIDGE-01-R8.1` (Astra §15 권고 작업 단위)
- 산출물 경로: `/workspace/downloads/iaas-real-execution-bridge-01-r8-1/` (**35파일**, `SHA256SUMS.txt` 34/34 OK)
- 보호 기준선: **870엔트리 / 42,368,874 B** (기존 835 + R8 35파일) 변경·누락·추가 **0/0/0** — 시험 구간 대조 + 최종 `FINAL_870_POST_VALIDATION` 관측 양쪽
- 합성 회귀: **244/244 PASS / 0 FAIL** (기존 244개 시험 ID **전원 보존**, 신규 시험 ID **0**) — `R8-FA-02`에 `REB9-N01` 하위 사례 5종 추가
- 교정 전 반례: **5/5 재현** (`pre-fix-counterexamples-r8-1.json`, R8 기준선 읽기 전용)
- 경계 유지: `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=False`, `PRE_A=NOT_RUN`, `EXECUTION=BLOCKED`, 실제 제품 `663건 NOT_RUN`, `D-03` 완전 분리, `/workspace/dart` 무변경, GitHub push 없음(Pilot-019 별도)

---

## 1. 지적별 교정 내역

### REB9-N01 (Medium — 유일한 차단) — 별도 확정 행 전 필드 비교의 키 존재·자료형 의미 손실

**원본 결함(R8)** — `bridge_ledger.py`의 별도 확정 행 전 필드 비교가 양쪽 `.get()` 값만 비교했다.

```python
diffs = [f for f in cmp_fields if separate_record.get(f) != rec.get(f)]
```

이 비교식은 (1) 키 부재와 명시적 `None`을 동일시하고(`command_pin_sha256`은 필수 키이지만 값은 nullable), (2) `int` 11 vs `float` 11.0, `int` 1 vs `bool` True 같은 자료형 차이를 값 동등(`==`)으로 흡수한다. 교정 전 반례 `pre-fix-counterexamples-r8-1.json`에서 R8 원본 기준으로 5개 하위 사례 전부 재현·기록했다.

**교정 (`bridge_ledger.py`)** — 과잉 설계 없이 비교식 한 곳과 헬퍼 하나만 교체했다.

- 신규 헬퍼 `_strict_record_field_equal(a, b)`:
  - `type(a) is type(b)` 강제 — `int` vs `bool` vs `float`을 구분한다(`11 != 11.0`, `1 != True`).
  - 중첩 `dict` — **키 집합이 같아야** 하고(키 부재 vs 명시적 `None` 구분) 모든 값을 재귀적으로 엄격 비교한다.
  - 중첩 `list`/`tuple` — 같은 구체 자료형·같은 길이·원소별 재귀 엄격 비교.
  - 그 외 — 같은 자료형에서 `a == b`.
- 비교식 교체 (`evaluate_final_acceptance_state` 10~11번 항목):

```python
diffs = [f for f in cmp_fields
         if (f not in rec) or (f not in separate_record)
         or not _strict_record_field_equal(rec[f], separate_record[f])]
```

- R8의 `REB8-N01` 별도 확정 행 필수성 계약(수용 소비자 `require_separate_record=True`)은 그대로 유지한다. 기존 분류·필드(`SEPARATE_RECORD_CONTENT_MISMATCH:<fields>`, `record_field_diffs`, `separate_record_consistent`, `verified`)는 **그대로 유지**했고, 공통 평가기 소비자 3곳(`recover()`, `verify_integrity()`, 파이프라인 사후 재조회 `evaluate_final_acceptance_post_state`)이 같은 교정을 자동으로 받는다.
- 공용 평가기 docstring 11번 항목에 엄격 비교 계약을 명시했다.

**Astra REB9-N01 종결 확인 조건 대응**

| 하위 사례 (targeted_subcase) | 기대 | R8 동작(교정 전) | R8.1 결과 | 증거 |
|---|---|---|---|---|
| 정상 동일 행 | 수용 유지 | 수용 | **수용 유지** | `R8-FA-02`.`normal_equal_record_acceptance_retained` · `R8-FA-01`(e) · 정상 trial |
| 주 레코드 nullable 필드 존재·별도 행 키 누락 | 거절 | 수용(오판) | **거절** `SEPARATE_RECORD_CONTENT_MISMATCH:command_pin_sha256` | `R8-FA-02`.`nullable_required_field_missing_from_separate_record` |
| 별도 행에 값이 null인 추가 키 | 거절 | 수용(오판) | **거절** `SEPARATE_RECORD_CONTENT_MISMATCH:unexpected_null_field` | `R8-FA-02`.`additional_null_valued_field` |
| 양쪽 모두 명시적 null | 수용 | 수용 | **수용 유지** | `R8-FA-02`.`explicit_null_present_in_both_records` |
| 사건 순번 자료형 차이(int 11 vs float 11.0, int 1 vs bool True) | 거절 | 수용(오판) | **거절** `SEPARATE_RECORD_CONTENT_MISMATCH:confirmation_event_seq` | `R8-FA-02`.`strict_confirmation_event_seq_type_equality` |
| 기존 별도 행 전체 부재 | 거절 유지 | 거절 | **거절 유지** | `R8-FA-01` · `R8-FA-02` |
| 기존 별도 행 비객체 | 거절 유지 | 거절 | **거절 유지** | `R8-FA-02` |
| 기존 일반 내용 차이 | 거절 유지 | 거절 | **거절 유지** | `R8-FA-02` · `R7-FA-04` |

추가로 중첩 구조 재귀 엄격 비교를 같은 시험에서 확인한다(`nested_equal_acceptance_retained`, `nested_int_vs_float_refused`, `nested_int_vs_bool_refused`, `nested_key_missing_refused`). 파이프라인 사후 평가기와 `recover()`도 같은 하위 사례로 거절됨을 확인했다(`strict_pipeline`, `strict_recover` — `completion_accepted=False`, `reason_code=SEPARATE_RECORD_CONTENT_MISMATCH`, `auto_rerun_allowed=False`, `approval_reuse_allowed=False`).

**R8-FA-02에 추가한 권고 하위 사례 5종 (시험 ID 추가 아님, 기존 ID 사용)**

- `nullable_required_field_missing_from_separate_record`
- `additional_null_valued_field`
- `explicit_null_present_in_both_records`
- `strict_confirmation_event_seq_type_equality`
- `normal_equal_record_acceptance_retained`

### REB9-OBS-01 (Low) — R8 합성 시험 식별자 및 설명의 R7 잔존

- `emit_synthetic_trial_artifact.py`:
  - 실행 ID `EXEC-SYNTH-TRIAL-R7` → **`EXEC-SYNTH-TRIAL-R8.1`**
  - 승인 레코드 ID `SYNTH-TRIAL-APPROVAL-R7` → **`SYNTH-TRIAL-APPROVAL-R8.1`**
  - `approval_reference` · `claim_boundary` · docstring의 R7 문구 → **R8.1**
- `synthetic-pipeline-trial.json` 재생성: `execution_id=EXEC-SYNTH-TRIAL-R8.1`, `synthetic_evidence.execution_id/approval_record_id`, `sealed_receipt.execution_id/approval_record_id` 모두 R8.1 식별자이며 **R7 문자열 0회**. 정상 완료(`COMPLETED`/`SYNTHETIC_VALIDATION_PASS`), 8상태·11사건, 영속 GO 8/8, 완료 전 검증 11/11, 최종 확정·별도 레코드 일치(`separate_record_required=true`·`separate_record_consistent=true`)가 그대로 유지된다. R8 원본은 수정하지 않았다.

### REB9-OBS-02 (Low) — 기대값/설명 변경 표의 고유 시험 ID 집계

- **R8 보고서 정정**: R8 보고서 §2 표의 고유 기존 시험 ID는 9개(`OUT-09`, `OUT-15`, `R7-OWN-03`, `R7-FA-05`, `R7-POST-01`, `TR-04`, `OUT-01`, `POST-01`, `POST-05`)이므로 단순 차감은 `238 − 9 = 229`가 맞다. R8 보고서의 "나머지 230개 무수정" 서술은 산술 오기이며, **잔여 229개**가 정확한 수량이다(기존 238 ID 보존 결과에는 영향 없음).
- **R8.1 변경 집계(중복 제거 기준)** — R8.1은 기존 244개 ID 중 **고유 8개 ID**만 갱신했다.

| ID | 실행/기대값 로직 | 설명 | 비고 |
|---|---|---|---|
| `R8-FA-02` | 변경 | 변경 | `REB9-N01` 엄격 비교 하위 사례 5종 + 중첩/파이프라인/recover 검증 추가, reqs에 `REB9-N01` 추가 |
| `POST-01` | 변경 | 변경 | `final_870_post_validation` · `REB9-OBS-03` 관측 구간 분리 마커 검증 추가 |
| `OUT-15` | 변경 | 변경 | R8 기준선 보호(37→R8 35파일 SHA 34/34, 870엔트리 루트) 추가, `r8_1` 사고 카운트·작업단위 R8.1 |
| `POST-05` | 변경 | 변경 | R8.1/870 서술 기준으로 검증 갱신 |
| `R7-POST-01` | 변경 | 변경 | `FINAL_870_POST_VALIDATION` · `REB9-OBS-03` 마커 검증 추가 |
| `TR-04` | — | 변경 | 설명만 R8.1 의존성 매니페스트로 갱신 |
| `OUT-01` | — | 변경 | 설명만 R8.1 출력/임시 루트로 갱신 |
| `R7-POST-02` | — | 변경 | 설명만 R8.1 세대명으로 갱신 |

- 집계: 실행·기대값 로직 변경 **5개**(`R8-FA-02`, `POST-01`, `OUT-15`, `POST-05`, `R7-POST-01`) · 설명만 갱신 **3개**(`TR-04`, `OUT-01`, `R7-POST-02`) · 두 범주 중첩 **5개**(위 5개는 설명도 함께 갱신) · **중복 제거 후 총 변경 ID = 8개** · **무수정 236개**(244 − 8).
- 제너레이션 토큰의 기계적 공통 치환(`BRIDGE_R8_DIR`→`BRIDGE_R8_1_DIR`, `post_validate_r8`→`post_validate_r8_1`, `r8_execution_dependency_set`→`r8_1_execution_dependency_set` 등)으로 함수 본문 식별자 문자열이 바뀐 시험 함수 36개는 위 논리·기대값·설명 변경 집계에 넣지 않았다(의미 변화 없음).

### REB9-OBS-03 (Low) — 최종 관측 시각의 포함 범위

`post_validate_r8_1.py` / `post-validation.json`에서 보호 대상 관측·대조 구간과 선행 자료 확인 종료 시각을 분리 기록한다.

- `observation_interval` — **보호 대상 870엔트리 전수 재해시 스냅샷 캡처 + before 대조 구간만**으로 한정 (`scope: PROTECTED_TARGET_REHASH_AND_COMPARE_ONLY`, `excludes_prior_material_checks: true`). `what_happened_in_interval` 문구도 이 구간만 설명하도록 정정했다.
- `prior_materials_confirmation` — 관측 구간 **이후**의 선행 산출물 inventory + 필수 선행 검증 자료 9종 읽기·확인 + 종료 결정 구간을 별도 시간 필드로 기록 (`started_at_kst`, `ended_at_kst`, `duration_seconds`, `final_exit_decision_at_kst`, `post_observation_phase_started_at_kst`).
- `observation_time_fields_separation` — 두 구간의 시작·종료 및 `final_exit_decision_at_kst`를 필드별로 병기.
- 기존 `REB8-OBS-02` 논리곱(`final_exit_success = content_identity ∧ observation_order ∧ required_prior_materials`)과 필수 선행 검증 자료 9종 목록은 그대로 유지한다(파일명만 R8.1 산출물 기준: `pre-fix-counterexamples-r8-1.json`, `00-BRIDGE-01-R8.1-REPORT.md`).

---

## 2. 기존 244개 시험 ID 보존 및 갱신 요약

- `EXPECTED_TEST_IDS` = 기존 244개 그대로 (`LEGACY 102` − Z-01 처리 포함 기존 구성 + R2 28 + R3 34 + R4 26 + R5 14 + R6 17 + R7 17 + R8 6 + Z-01). **신규 시험 ID 0개**, 폐기 ID 0개.
- `test-results.json`: `total=244`, `passed=244`, `failed=0`, `all_pass=true`, `preserved_238_ids_preserved=true`, `r8_1_preserved_244_ids_preserved=true`, `r8_new_tests_total=6`, `r8_post_confirm_faults_total=9`, 시험 구간 `2026-12-30T22:47:45~22:48:44 KST`.
- `trace-consistency-check.json`: `all_consistent=true`, `plan_equals_results=true`, `results_equals_trace=true`, `expected_total=244`, `r8_new_ids_present=true`, `required_requirement_keys_present=true`, `result_failed_ids=[]`. 필수 요구 키에 `REB9-N01`(R8-FA-02) · `REB9-OBS-03`(POST-01)를 추가했다.
- `r8_1_correction` 요약 필드: `test_ids_added=0`, `r8_fa02_targeted_subcases` 5종 전부 `true`, `r8_fa02_targeted_subcases_all_ok=true`, `r8_fa02_strict_ok=true`.
- 카운터 출처 4분류 유지: `original_chmod_count=0`, `network_calls=0`, `synthetic_temp_root_cleanup_remaining=0`, 실승인·실실행·PRE-A 실측·L3 = `CODE_PATH_BLOCKED`.

---

## 3. 교정 전 반례 재현 (`pre-fix-counterexamples-r8-1.json`) — 5/5

- R8 기준선 `/workspace/downloads/iaas-real-execution-bridge-01-r8/`: **35파일 / 2,332,973 B**, `SHA256SUMS.txt` 34/34 OK(파일 SHA-256 `cec5c1e1…ee5802`), aggregate `e838860d3f0164c0d035cac88b86fd21097f4c8104c6e165da9897563c08eefb` 일치. R8 원본 무수정(읽기 전용 import·열람만, `sys.dont_write_bytecode`). R7~R1 핀도 일치.
- R8 코드에서 실제 재현한 5개 하위 사례(관찰값):

| 하위 사례 | R8 관찰 | R8.1 기대 |
|---|---|---|
| `nullable_required_field_missing_from_separate_record` | `verified=True` · `separate_record_consistent=True` · diffs `[]` (주 레코드 `command_pin_sha256=None`, 별도 행 키 부재) | 거절, diff `command_pin_sha256` |
| `additional_null_valued_field` | `verified=True` · diffs `[]` (별도 행 추가 키 `unexpected_null_field: None`) | 거절, diff `unexpected_null_field` |
| `explicit_null_present_in_both_records` | `verified=True` · diffs `[]` (양쪽 키 존재 + 명시적 null) | 수용 유지 |
| `strict_confirmation_event_seq_type_equality` | int 11 vs float 11.0 → `verified=True`, int 1 vs bool True → `verified=True` | 둘 다 거절, diff `confirmation_event_seq` |
| `normal_equal_record_acceptance_retained` | `verified=True` · diffs `[]` | 수용 유지 |

- `counterexample_count=5`, `defect_reproduced_count=5`, `all_defects_reproduced=true`, `all_pre_fix_defects_reproduced=true`, `prefix_temp_root_residue=0`.

---

## 4. 합성 회귀 244/244

- `test-results.json`: `total=244`, `passed=244`, `failed=0`, `all_pass=true`.
- `R8-FA-02`: `strict_subcases` 5종 전부 `true`, `strict_ok=true`; `strict_pipeline.verified=false`(diff `command_pin_sha256`), `strict_recover.completion_accepted=false`·`reason_code=SEPARATE_RECORD_CONTENT_MISMATCH`·`auto_rerun_allowed=false`·`approval_reuse_allowed=false`.
- 기존 R8 표적 시험 6건(`R8-FA-01`, `R8-FA-02`, `R8-FA-03`, `R8-REC-01`, `R8-OWN-01`, `R8-POST-01`)과 238개 회귀 시험 모두 PASS 유지.
- 새 요약 `r8_1_correction`으로 5종 하위 사례 결과를 기계 판독 가능하게 기록.

---

## 5. 보존 대조 (870엔트리 / 42,368,874 B, 0/0/0) 및 최종 관측

- **시험 구간 대조** `preservation-comparison.json`: before `22:47:38` → after `22:48:59 KST`(81초), **870엔트리 / 42,368,874 B**, changed/missing/added **0/0/0**, 기존 598/R1 28/R2 32/R3 35/R4 35/R5 37/R6 35/R7 35/**R8 35** 각각 동일. 선행 835(40,035,901 B), 800, 765, 728, 693 합계도 각각 동일.
- **최종 관측** `post-validation.json` (`FINAL_870_POST_VALIDATION`, REB7-OBS-01 + REB8-OBS-02 + REB9-OBS-03): 모든 R8.1 산출물(trial·pre-fix 반례·시험 결과·의존성 매니페스트·보고서·`final-validation.json`) 생성 완료 **이후 마지막 단계**에서 870엔트리 전수 재해시 → `all_identical=true`, `total_changed/missing/added=0/0/0`, `after_total_870={870, 42,368,874}`, `observation_started_after_last_other_artifact=true`.
  - **종료 성공 결합**: `content_identity_result.all_identical=true` ∧ `observation_procedure_result.observation_started_after_last_other_artifact=true` ∧ `required_prior_validation_materials_result.ok=true`(필수 선행 자료 9종 성공, `final-validation.json all_valid=true`, `issues=[]`) → **`final_exit_success=true`, 종료 코드 0**.
  - **REB9-OBS-03 분리 기록**: `observation_interval`은 보호 대상 재해시·대조 구간만(선행 자료 확인 미포함), `prior_materials_confirmation`에 선행 자료 확인 시작·종료·`final_exit_decision_at_kst` 별도 기록.
  - 관측 후 생성 파일은 `SHA256SUMS.txt`(체크섬 매니페스트)뿐임을 기록.
- `final-validation.json`: `all_valid=true`, `issues=[]`; R8 baseline 34/34·35파일(SHA `cec5c1e1…`), R7·R6·R5·R4·R3·R2·R1·original bridge-01 전 세대 SHA256SUMS 전수 일치. `final_post_validation_step.pending_after_this_file=true`.

---

## 6. 합성 통합 파이프라인 trial (`synthetic-pipeline-trial.json`)

- `execution_id=EXEC-SYNTH-TRIAL-R8.1`, `approval_record_id=SYNTH-TRIAL-APPROVAL-R8.1`.
- `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `synthetic_evidence.final_trust_verdict=PASS`.
- `final_acceptance_confirmed=true`, `final_acceptance_transaction_committed=true`, `final_acceptance_post_commit_reread_verified=true`, `final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_content_verified=true`.
- R8.1 수용 계약: `final_acceptance_post_read_evaluation.verified=true`, `separate_record_required=true`, `separate_record_present=true`, `separate_record_consistent=true`, `separate_lookup_state=SEPARATE_ROW_PRESENT`, `failures=[]`.
- `synthetic_only=true`, `real_execution=false`, `approval_issued=false`. R7 잔존 문자열 0회.

---

## 7. 의존성 매니페스트 (`execution-input-manifest.json`)

- R8.1 실행 의존 집합: AST import closure 9 + 명시 비-AST 3 = **12파일 / 528,778 B**, `self_verification_on_build.ok=true`, `issues=[]`.
- R8 → R8.1 동일 집합(AST 9 + 명시 3 = 12) 기계 매핑, `r8_1_correction_tool_set`(검증·교정 도구 8파일, `TOOL_NOT_EXECUTION_INPUT`), 보존 참조 집합에 `r8_deliverable_35` 추가.

---

## 8. 산출물 목록 (`/workspace/downloads/iaas-real-execution-bridge-01-r8-1/`, 35파일)

- 보고/검증: `00-BRIDGE-01-R8.1-REPORT.md`, `final-validation.json`, `post-validation.json`, `execution-input-manifest.json`, `preservation-before.json`, `preservation-after.json`, `preservation-comparison.json`, `pre-fix-counterexamples-r8-1.json`, `synthetic-pipeline-trial.json`, `test-results.json`, `test-log.txt`, `requirements-trace.json`, `trace-consistency-check.json`, `SHA256SUMS.txt`
- 모듈: `bridge_approval.py`, `bridge_boundary.py`, `bridge_command_pins.py`, `bridge_dependency_manifest.py`, `bridge_evidence.py`, `bridge_ledger.py`, `bridge_manifest_verify.py`, `bridge_output_guard.py`, `bridge_phase_evidence.py`, `bridge_pipeline.py`, `bridge_precheck_guard.py`, `bridge_supervisor.py`, `bridge_test_child.py`
- 스크립트: `build_execution_dependency_manifest.py`, `capture_r8_1_preservation_snapshot.py`, `compare_r8_1_preservation.py`, `emit_synthetic_trial_artifact.py`, `finalize_r8_1_validation.py`, `post_validate_r8_1.py`, `reproduce_r8_1_prefix_counterexamples.py`, `run_bridge_r8_1_tests.py`

---

## 9. 한계·미확인 사항

- 본 작업은 합성·정적 검증 범위다. 실제 HK 승인 채널·외부 실행자·영속 원장 위치·L3 실측은 미확정이며, `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=False`, `PRE_A=NOT_RUN`, `EXECUTION=BLOCKED`, 실제 663건 `NOT_RUN`을 유지한다.
- `preservation` 대조는 전후 두 관측 시점의 파일별 SHA-256 동일성만 입증한다(연속 무변경 보증 아님, `proven_whole_period_no_change_warranty=false`).
- 평가기 단독 사용(`evaluate_final_acceptance_state`, `require_separate_record=False`)은 순수 평가 범위로 남아 있으며, 별도 행 없는 상태에서 `verified=True`를 반환할 수 있다. 이는 감사 수용 판정이 아니며 수용 소비자(recover·verify_integrity·파이프라인 사후 재조회)는 모두 `evaluate_final_acceptance_for_acceptance`를 사용한다.
- `REB7-N02` 대안 A(자동 삭제 포기·보존·보고)와 `REB7-N01` 활성 작업 단위 앵커 정책은 그대로 유지했다.
- `Pilot-019` 게시는 완료 보고 후 별도 게시 작업(승인에 따라)으로 진행한다.

---

## 회신 형식 (요청) — 맨 마지막 요약 JSON 블록

**기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라.**

구체적으로:

1. **본문 = 상세 기술 검토 보고서**: 회신 첫머리부터 사람이 읽는 상세 보고서를 작성해 주세요. ① 전체 판정과 근거, ② 지적 4건(`REB9-N01` Medium(유일 차단) · `REB9-OBS-01`·`REB9-OBS-02`·`REB9-OBS-03` Low) 재판정 표(항목·판정·근거·확인 파일·행·수치), ③ 교정 범위 4건(R8.1-A 엄격 필드 비교·R8.1-B 합성 시험 식별자 정정·R8.1-C 집계 정정·R8.1-D 관측 구간 분리)별 확인 결과, ④ 244개 시험(기존 244 ID 전원 보존, 신규 ID 0 — `R8-FA-02`에 `REB9-N01` 하위 사례 5종 추가) 재검증 결과(통과 확인·미흡 항목), ⑤ 교정 전 반례 5/5 재현 타당성 확인(R8 기준선 읽기 전용), ⑥ R8.1 합성 통합 파이프라인(`EXEC-SYNTH-TRIAL-R8.1`·`SYNTH-TRIAL-APPROVAL-R8.1`) 검토 결과, ⑦ 10개 핵심 검토 항목(`focus_reviews`)별 검토 결과, ⑧ 보존 870엔트리 `0/0/0`·관측 범위(시험 구간 22:47:38~22:48:59 KST 81초 + 모든 산출물 후 마지막 `FINAL_870_POST_VALIDATION` 관측: `observation_interval` 22:51:02.702~22:51:03.300 KST 0.5981초, `prior_materials_confirmation` 22:51:03.303~22:51:03.306 KST, `final_exit_decision_at_kst` 22:51:03.306)·`final_exit_success`·`R2 08:49 KST 사고 기록 보존 + R3/R4/R5/R6/R7/R8/R8.1 신규 사고 0건`·R3 시작 시각 정오표(13:01:15→13:01:11 KST)·R4 N06 계측 필드 정오표 유지·종료 코드 계약·R8 기대값·설명 갱신 공개(`OUT-09` rc 1 포함)·R7 활성 앵커·대안 A fail-safe 정책 유지·경계(`d03_isolated`, `/workspace/dart` 무변경, 실제 663건 `NOT_RUN`, `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=False`, `PRE_A=NOT_RUN`, `EXECUTION=BLOCKED`) 확인, ⑨ 원문 코드·JSON 대조 근거(파일:행 인용), ⑩ 잔여·신규 결함 목록(ID·심각도·요약·근거), ⑪ 미확인·경계 표기 검토, ⑫ 권고 조치를 **생략·요약 없이 전부** 적어 주세요. 표·근거 인용·판정 이유를 빠뜨리지 말아 주세요.
2. **맨 마지막 = 기계 검증용 요약 JSON 블록 하나**: 상세 보고서 본문이 끝난 뒤, 문서의 **맨 마지막**에 ```` ```json ... ``` ```` 코드 블록 **하나**를 두고 그 안에 아래 형식의 JSON 객체 **하나**를 넣어 주세요. 이 블록이 Pickle 수신 검증기의 파싱 대상입니다.

요약 JSON 필수 필드 (`IAAS-ASTRA-REPLY-V1`):

- `transport_version`: `"IAAS-ASTRA-REPLY-V1"`
- `case_id`: `"IAAS-BRIDGE-01-R8.1-PILOT-019"`
- `pilot_id`: `"IAAS-BRIDGE-01-R8.1-PILOT-019"`
- `work_unit`: `"IAAS-REAL-EXECUTION-BRIDGE-01-R8.1"`
- `in_reply_to`: `"IAAS-REAL-EXECUTION-BRIDGE-01"`
- `reply_to_message_id`: `"MSG-a9942dfc9a2cdef837dc294c433ea15e"` (`00-CASE-MANIFEST.json`의 `message_id` 값)
- `round`: `10` (BRIDGE-01 스레드 — Handover v14.9 `FAIL — SINGLE COMPARISON CONTRACT CORRECTION REQUIRED` 이후 R8.1 재검토 라운드)
- `auditor`: `"ASTRA"`
- `manifest_sha256`: `00-CASE-MANIFEST.json` **파일 바이트 그대로**의 SHA-256 (64자리 소문자 hex)
- `verdict`: `"PASS"`(R8.1 교정이 요구를 충족·결함 해소) / `"FAIL"`(미흡·결함 잔존) / `"BLOCK"`(파일을 읽지 못함 — GitHub 본문 접근 차단 시)
- `rationale`: 전체 판정 이유 1문장 이상
- `finding_reassessment`: **4개 항목** 배열 — `REB9-N01`, `REB9-OBS-01`, `REB9-OBS-02`, `REB9-OBS-03`. 각 원소: `{"id": "REB9-N01", "verdict": "CLOSED|PARTIAL|OPEN|NOT_VERIFIED", "summary": "재판정 요약", "evidence_ref": "확인한 파일·행·수치"}`
- `test_verification`: 객체 하나 — `{"total": 244, "verified_pass": <int>, "verified_fail": <int>, "failed_test_ids": [<실패 시험 id>], "preserved_244_ids_preserved": <bool>, "preserved_238_ids_preserved": <bool>, "new_test_ids_added": 0, "summary": "...", "evidence_ref": "..."}` (244 시험 재검증 집계)
- `pre_fix_repro_verification`: 객체 하나 — `{"total": 5, "verified_reproduced": <int>, "failed_repro_ids": [<재현 안 된 id>], "summary": "...", "evidence_ref": "..."}` (교정 전 반례 5건 재현 확인)
- `focus_reviews`: 객체 하나에 아래 **10개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}` — 키: `strict_record_field_equality_review`, `r8_fa02_subcase_coverage_review`, `synthetic_trial_identifier_review`, `change_count_transparency_review`, `observation_interval_separation_review`, `prior_separate_record_contract_retention_review`, `prior_invariant_retention_review`, `synthetic_pipeline_r8_1_review`, `preservation_870_and_incident_record_review`, `regression_and_trace_consistency_review`
- `artifacts_verified`: 읽고 확인한 파일의 `{"artifact_id", "sha256"}` 목록 — 값은 `00-CASE-MANIFEST.json`의 `files[]` 사용(예: `REQUEST` = 이 문서, `bridge-01-r8-1/00-BRIDGE-01-R8.1-REPORT.md`, `bridge-01-r8-1/test-results.json`, `bridge-01-r8-1/bridge_ledger.py`, `bridge-01-r8-1/post_validate_r8_1.py`, `bridge-01-r8-1/post-validation.json`, `bridge-01-r8-1/pre-fix-counterexamples-r8-1.json`, `bridge-01-r8-1/synthetic-pipeline-trial.json`, `bridge-01-r8-1/preservation-comparison.json` 등). 최소한 `REQUEST`와 `bridge-01-r8-1/00-BRIDGE-01-R8.1-REPORT.md`를 포함해 주세요.
- `findings`: 발견 사항 배열 (없으면 `[]`). 각 원소: `{"id", "severity": "Critical|High|Medium|Low|Info", "summary", "evidence_ref"(선택)}`
- `additional_material_requests`: 추가 자료 요청 배열 (없으면 `[]`). 각 원소: `{"request_id", "paths", "reason"}`
- `approval_issued`: **항상 `false`** — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `issued_at_utc`: 회신 시각 UTC (예: `2026-12-30T14:10:00Z`)
- (권장, 선택) `track_review`, `recommended_disposition`, `verification_scope`, `preservation_review`, `handover` — 이전 회신과 같은 형식의 참고 블록

요약 JSON 골격(값은 직접 확인해서 채웁니다):

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-BRIDGE-01-R8.1-PILOT-019",
  "pilot_id": "IAAS-BRIDGE-01-R8.1-PILOT-019",
  "work_unit": "IAAS-REAL-EXECUTION-BRIDGE-01-R8.1",
  "in_reply_to": "IAAS-REAL-EXECUTION-BRIDGE-01",
  "reply_to_message_id": "MSG-a9942dfc9a2cdef837dc294c433ea15e",
  "round": 10,
  "auditor": "ASTRA",
  "manifest_sha256": "<00-CASE-MANIFEST.json 바이트의 SHA-256>",
  "verdict": "PASS",
  "rationale": "...",
  "finding_reassessment": [
    {"id": "REB9-N01", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB9-OBS-01", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB9-OBS-02", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB9-OBS-03", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."}
  ],
  "test_verification": {
    "total": 244,
    "verified_pass": 244,
    "verified_fail": 0,
    "failed_test_ids": [],
    "preserved_244_ids_preserved": true,
    "preserved_238_ids_preserved": true,
    "new_test_ids_added": 0,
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
    "strict_record_field_equality_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "r8_fa02_subcase_coverage_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "synthetic_trial_identifier_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "change_count_transparency_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "observation_interval_separation_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "prior_separate_record_contract_retention_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "prior_invariant_retention_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "synthetic_pipeline_r8_1_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "preservation_870_and_incident_record_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "regression_and_trace_consistency_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  },
  "artifacts_verified": [
    {"artifact_id": "REQUEST", "sha256": "<01-REVIEW-REQUEST.md의 sha256>"},
    {"artifact_id": "bridge-01-r8-1/00-BRIDGE-01-R8.1-REPORT.md", "sha256": "<해당 파일 sha256>"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2026-12-30T14:10:00Z"
}
```

> GitHub 본문 접근이 차단되어(`verdict: "BLOCK"`) HK의 단일 원문 번들(`all38.zip` 등) 병행 전달분으로 검토를 진행한 경우에도 같은 형식으로 회신해 주시고, `rationale`에 어떤 경로로 파일을 수신했는지 적어 주세요.
