# 01 — IAAS 실제 실행 브릿지 R8 (`IAAS-REAL-EXECUTION-BRIDGE-01-R8`) 독립 기술 검토 요청서 (`IAAS-BRIDGE-01-R8-PILOT-018`)

- 케이스 ID: `IAAS-BRIDGE-01-R8-PILOT-018` · 파일럿 ID: `IAAS-BRIDGE-01-R8-PILOT-018` · 작업 단위: `IAAS-REAL-EXECUTION-BRIDGE-01-R8` — Astra Handover v14.8 (`FAIL — LIMITED FINAL CORRECTION REQUIRED`, `REB8-N01` Medium 유일 차단 · `REB8-OBS-01`·`REB8-OBS-02`·`REB8-OBS-03` Low 비차단) 대응 최종 제한 교정 + 합성 통합 검증(R8) **35파일** 독립 검토 의견 요청
- 검토 단위: `IAAS-REAL-EXECUTION-BRIDGE-01-R8` (상시 연동 승인 `IAAS-EARLY-INTEROP-L1-PILOT-001` 범위 내) · 최종 승인자: `HK`(단독) · **`approval_issued: false`** · **`REAL_EXECUTION_LAYER_READY=False`** · **`PRE_A=NOT_RUN`** · **`EXECUTION=BLOCKED`** · **`d03_isolated: true`** · **`d03_mixed: false`** · **`iaas_only: true`** · **`execution_count: 0`** · **`real_regression_663_executed: 0`** · **실제 제품 663건 `NOT_RUN`**
- 회신 대상(`in_reply_to`): `IAAS-REAL-EXECUTION-BRIDGE-01` (Astra **Handover v14.8**, `IAAS-BRIDGE-01-R7-PILOT-017` Round 8 판정 **`FAIL — LIMITED FINAL CORRECTION REQUIRED`** — 선행 5건 중 `4 CLOSED`(`REB7-N01`·`REB7-N02`·`REB7-OBS-01`·`REB7-OBS-02`)·`1 PARTIAL`(`REB7-N03`), 신규 Critical 0건·High 0건, Medium 1건 `REB8-N01`(유일 차단) · 비차단 관찰 3건 `REB8-OBS-01`·`REB8-OBS-02`·`REB8-OBS-03`; 회신 원문 `/workspace/iaas-interop/inbox/IAAS-BRIDGE-01-R7-PILOT-017-R8/reply-raw.txt`, 104,362B, 2,232행, SHA-256 `65bb447402ffa668ad2e23ed4035ea048cdd4203f1a9e0f7e687c091e30b1004`)
- **이 요청은 실제 실행 브릿지(`BRIDGE-01`) 스레드의 R8 재검토(round 9)입니다.** READINESS-01 스레드(Round 5 `PASS`로 종결)나 실행 제어 계층 EL-R1 스레드(`CB-FINAL Pilot-005 = PASS`로 종결)의 연장 라운드가 아니며, `D-03` 감사와도 무관합니다.
- 승인 참조: HK `#179944`(선택 카드 응답 — "① `IAAS-REAL-EXECUTION-BRIDGE-01-R8` 최종 제한 교정 착수 (`REB8-N01` + `OBS-01~03`, 신규 6건 → 244시험, 완료 시 `Pilot-018` 자동 게시)") · HK `#179682` · HK `#179503` · HK `#179330` · HK `#179326` · HK `#179141` · HK `#179137` · HK `#178946` · HK `#178936` · HK `#178608` · HK `#178255` · HK `#178502` · HK `#176057`(감사자료 전용 `rhk103/DART-` 완료 시 자동 게시 지시)
- 생성: 2026-12-30T13:17:43Z · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 중계: `HK`
- `message_id`: `MSG-b89d13f97594aed9bacc30689ffa68e1` (`00-CASE-MANIFEST.json`의 `message_id`와 동일)
- 이 폴더의 `bridge-01-r8/` **35파일**은 R8 산출물 **원본 바이트 그대로**입니다(`bridge-01-r8/SHA256SUMS.txt` **34/34 OK**, 자기 제외·비순환; 상위 `SHA256SUMS.txt` **37/37 OK** = 제어 2파일 + `bridge-01-r8/` 35파일, 자기 제외·비순환). 승인 발급은 하지 않으며, **검토 의견만** 회신해 주세요.
- 이 게시물은 **IAAS 전용**입니다(`D-03` 감사 폴더·산출물과 무관·미혼합, `d03_isolated: true`, `d03_mixed: false`).
- 이 폴더를 추가하는 커밋의 부모는 `9860f0dbe41194bc2f763f32340b2b53d5f85329`(현재 `main` HEAD = 직전 IAAS 게시물 `iaas-bridge-01-r7-pilot-017/` 커밋, 같은 `BRIDGE-01` 스레드 R7, 무수정)입니다. 직전 IAAS 게시물은 `iaas-bridge-01-r7-pilot-017/`(커밋 `9860f0dbe41194bc2f763f32340b2b53d5f85329`, round 8)이며 이번 커밋은 새 폴더 `iaas-bridge-01-r8-pilot-018/`만 추가하고 이전 `iaas-*`·`d03-*` 폴더들은 수정·삭제하지 않습니다.
- **링크는 커밋 고정 `raw` URL만 사용합니다**(일반 `github.com` 폴더 화면(`tree`) 링크는 쓰지 않습니다).

## 0. 목적과 회신 요청 (요약)

1. Astra Handover v14.8(`IAAS-BRIDGE-01-R7-PILOT-017` Round 8 판정 **`FAIL — LIMITED FINAL CORRECTION REQUIRED`**)의 유일한 종결 차단 지적 **`REB8-N01`**(Medium)과 비차단 관찰 **`REB8-OBS-01`**·**`REB8-OBS-02`**·**`REB8-OBS-03`**(Low) 전부에 대응해 `IAAS-REAL-EXECUTION-BRIDGE-01-R8`를 **최종 제한 교정**으로 완료했습니다. 새 설계·대규모 시험 증설 없이, Astra Round 8 권고(`R8-A`·`R8-B`·`R8-C`) 범위에서 교정했습니다: `REB8-N01`(**수용 계약 분리** — 단독 평가기 범위와 `require_separate_record=True` 수용 계약 `evaluate_final_acceptance_for_acceptance` 분리, `recover()`·`verify_integrity()`·파이프라인 사후 재조회가 모두 수용 계약을 사용해 별도 확정 행 부재 `None`을 검사 생략이 아닌 명시적 실패 `SEPARATE_RECORD_REQUIRED_MISSING`으로 거절, 비객체는 `SEPARATE_RECORD_NOT_OBJECT`, 객체는 전 필드 일치 강제 `SEPARATE_RECORD_CONTENT_MISMATCH:<필드>`), `REB8-OBS-01`(`guarded_replace_text`에서 `data = text.encode(encoding)`을 `os.open` **이전**으로 이동해 인코딩 예외 시 FD 누수 0), `REB8-OBS-02`(`post_validate_r8.py` 최종 종료 성공 = `all_identical` ∧ 관측 순서 ∧ 필수 선행 검증 자료 9종 성공의 **논리곱**, `return 0 if final_exit_success else 1`), `REB8-OBS-03`(`recover()` 비객체 `fas` 방어 — `.get()` 호출 없이 구조화된 미확정 응답 반환, `R7-FA-05`가 `verify_integrity()`를 **실제 호출**하도록 강화 + 설명 범위 일치). 결함 원인을 실제로 제거했는지 원문 코드·JSON·문서 기준으로 독립 검토해 주세요. 각 지적은 `CLOSED` / `PARTIAL` / `OPEN` / `NOT_VERIFIED` 중 하나로 판정해 주세요.
2. 특히 아래 **10가지 핵심 검토 항목**(`focus_reviews`)을 중점 확인해 주세요: ① **별도 확정 행 필수성 수용 계약**(`REB8-N01` — `bridge_ledger.py` `evaluate_final_acceptance_state(fa_state, *, execution_state, separate_record, execution_id, require_separate_record=False, separate_lookup_state=None)`(L237)는 **기본 단독 평가 범위**이고, 확정 수용용 계약 `evaluate_final_acceptance_for_acceptance()`(L413, `require_separate_record=True`)를 신설해 `FINAL_ACCEPTANCE_EVALUATOR_SCOPES`(L222)로 두 범위를 기계 선언; 실제 수용 소비자 `recover()`(L1310)·`verify_integrity()`(L1582)·`bridge_pipeline.evaluate_final_acceptance_post_state()`(L77)가 전부 수용 계약 사용; 별도 조회 결과 `None`(행 부재·조회 전체 부재) → **`SEPARATE_RECORD_REQUIRED_MISSING`**(검사 생략 없음), 비객체 → **`SEPARATE_RECORD_NOT_OBJECT`**(형식 오류), 객체 → **전 필드 일치**(`FINAL_ACCEPTANCE_RECORD_FIELDS`(L203) ∪ 양쪽의 모든 키) 강제 후 하나라도 다르면 **`SEPARATE_RECORD_CONTENT_MISMATCH:<필드>`**; `separate_record_consistent=True` + 명시적 존재가 `verified=True`의 필수 조건; 조회 상태(`SEPARATE_ROW_PRESENT`/`SEPARATE_ROW_ABSENT`/`SEPARATE_LOOKUP_UNAVAILABLE`/`SEPARATE_LOOKUP_NOT_OBJECT`/`SEPARATE_ROW_FORMAT_ERROR`, L219) 기록; `recover()`는 `_classify_separate_lookup()`(L428)으로 별도 조회를 분류(조회 예외도 구조화된 결측 증거)하고 수용 계약 평가 실패 시 기존 커밋 기록은 보존하되 현재 수용을 거절 — `reason_code` ∈ {`SEPARATE_RECORD_REQUIRED_MISSING`/`SEPARATE_RECORD_FORMAT_ERROR`/`SEPARATE_RECORD_CONTENT_MISMATCH`}, `reason_class` ∈ {`SEPARATE_RECORD_EVIDENCE_MISSING`/`SEPARATE_RECORD_FORMAT_ERROR`/`RECORD_CONTENT_MISMATCH`}, `operator_followup=INDEPENDENT_SEPARATE_RECORD_LOOKUP_REQUIRED`, `auto_resume_allowed=False`·`auto_rerun_allowed=False`·`approval_reuse_allowed=False`·`independent_reverification_required=True`; `verify_integrity()`는 `_read_separate_final_acceptance_row()`(L1571)로 독립 재조회 후 동일 수용 계약으로 평가해 없으면 `FINAL_ACCEPTANCE_RECORD_BINDING_MISMATCH:<id>`와 함께 **`SEPARATE_RECORD_REQUIRED_MISSING:<id>`** 이슈, 형식 오류면 `SEPARATE_RECORD_FORMAT_ERROR:<id>`; 파이프라인 사후 재조회는 별도 행 없음(`SEPARATE_ROW_ABSENT`)·형식 오류(`SEPARATE_ROW_FORMAT_ERROR`)·덤프 부재(`SEPARATE_LOOKUP_UNAVAILABLE`)에서 `final_acceptance_confirmed=False`·`POST_COMMIT_REREAD_MISMATCH`(덤프 부재 시 `post_commit_dump_unavailable=True`)로 거절하고 커밋 기록 보존; 시험 전용 fault 3종 신설(`R8_POST_CONFIRM_FAULTS` 9종 — `…SEPARATE_ROW_ABSENT`, `…SEPARATE_ROW_FORMAT`, `…DUMP_UNAVAILABLE`, L177); 시험 `R8-FA-01~03`), ② **인코딩 이전 이동·FD 수명**(`REB8-OBS-01` — `bridge_output_guard.guarded_replace_text()`(L900): `data = text.encode(encoding)`(L973)이 `fd = os.open(p, flags)`(L976) **이전**으로 이동해 인코딩 실패 시 FD 자체가 열리지 않음(내용·inode 무변경), FD 개방 직후부터 신원 검증·쓰기·`fsync`·예외 전 경로가 하나의 `try/finally` 안에 있어 모든 종료 경로에서 FD 닫힘; 시험 `R8-OWN-01`이 인코딩 실패 3종(ASCII 변환 불가 2종·미지 코덱 1종)에서 FD 누수 0·내용·inode 불변·실패 후 정상 교체 가능·정적 순서(`text.encode` 위치 < `os.open` 위치) 확인), ③ **종료 결정 논리곱**(`REB8-OBS-02` — `post_validate_r8.py` `_final_exit_decision()`(L226)이 `all_identical` ∧ `observation_started_after_last_other_artifact` ∧ `required_materials_ok`의 논리곱을 `final_exit_success`로 정의, `return 0 if final_exit_success else 1`(L422); `_required_prior_materials_status()`(L134)가 필수 선행 검증 자료 9종(`final-validation.json` — 존재 + `all_valid=true` + `issues=[]`, `test-results.json`, `requirements-trace.json`, `trace-consistency-check.json`, `pre-fix-counterexamples-r8.json`, `synthetic-pipeline-trial.json`, `execution-input-manifest.json`, `preservation-comparison.json`, `00-BRIDGE-01-R8-REPORT.md`)의 존재·성공 판정; 내용 동일성(`content_identity_result`)과 관측 절차 정상성(`observation_procedure_result`)을 별도 결과로 기록; 시험 `R8-POST-01`이 8조합 진리표·가짜 선행 자료 디렉터리 3형태(부재/`all_valid=false`/전건 성공)·정적 종료문 검증; 실제 `post-validation.json`은 `final_exit_success=true`·`exit_code=0`), ④ **비객체 회복 반환 구조화**(`REB8-OBS-03` — `recover()`는 `isinstance(fas, dict)` 확인 후 아니면 `.get()` 없이 `action=COMPLETED_FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION`, `final_acceptance_state_not_object=True`, `final_acceptance_state_type=<타입명>`, `final_acceptance_evaluation_failures=[\"EVALUATION_INPUT_NOT_OBJECT\", …]`, `reason_code=reason_class=FINAL_ACCEPTANCE_STATE_FORMAT_ERROR`, 수용 거절·재실행/재사용 금지·독립 재검증 요구를 반환; 별도 조회(`get()`) 예외도 구조화된 결측 증거(`SEPARATE_LOOKUP_UNAVAILABLE` + `final_acceptance_separate_lookup_error`)로 반환; 시험 `R8-REC-01`이 None/list/str/int 4형태와 조회 예외 검증), ⑤ **`R7-FA-05` 실제 무결성 검증 강화**(`REB8-OBS-03` — ID 보존, 주석·설명을 실제 검사 범위에 맞추고 `verify_integrity()`를 실제로 호출: 정상 원장 `ok=True` → 실행 행 결합 변조(`executions.evidence_sha256`) 후 `ok=False`(`FINAL_ACCEPTANCE_RECORD_BINDING_MISMATCH`) → 복원 후 `ok=True`; 단독 평가기 범위와 등가 별도 행 수용 계약 분리 확인), ⑥ **기대값·설명 명시 갱신 투명 공개**(기존 238개 ID 전원 유지 — `OUT-09`(샌드박스 실행이 이제 rc 1: 테스트 시점 산출물 디렉터리에 `final-validation.json`이 없어 `REB8-OBS-02` 결합 조건상 `final_exit_success=False`, 가드 경계·배타 생성은 동일), `OUT-15`(R7 기준선 보호 추가 — 835엔트리, R7 SHA 34/34·35파일, 작업단위 `…-R8`), `R7-OWN-03`(fixture 경계 코드 `TEST_FIXTURE_OUTSIDE_R8_TMP_ROOT`), `R7-FA-05`, `R7-POST-01`(`FINAL_835_POST_VALIDATION`·`REB8-OBS-02` 마커), 설명·수치 갱신 `TR-04`·`OUT-01`·`POST-01`·`POST-05`; 보고서 §2), ⑦ **R7 핵심 정책 유지**(REB7-N01 활성 작업 단위 앵커 `WorkUnitAnchor`·`_ACTIVE_WORK_UNIT_ANCHOR`·`activation_token`·`evaluate_work_unit_claim()` CLAIM ONLY·`WORK_UNIT_ANCHOR_POLICY`와 REB7-N02 대안 A fail-safe(`FILE_OBJECT_CLEANUP_POLICY`, `delete_mechanism=NONE — NO_RENAME_NO_UNLINK_NO_CHMOD`, `PRESERVED_UNCERTAIN`/`DELETE_NOT_ATTEMPTED`, 읽기 전용 `lstat` 관찰, `classify_cleanup_status()` 5상태) 그대로 유지; R5·R6 계약(4항목 확정 행 교차검증, 승인 연결 5사건 체인, 동률 증명, `recover`/`verify_integrity` 동일 판정, `auto_rerun_allowed=false`, `approval_reuse_allowed=false`, 영속 GO 검증, 종료 코드 `0/2/78` 계약, R3 시작 시각 정오표 13:01:15→13:01:11 KST 원본 무수정, R4 N06 정오표 R5 기록 유지) 유지), ⑧ **R8 합성 통합 파이프라인**(`synthetic-pipeline-trial.json` — `execution_id=EXEC-SYNTH-TRIAL-R7`, `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `ledger_events` 11개 마지막 `FINAL_ACCEPTANCE_CONFIRMED`(seq 11), `final_acceptance_post_read_evaluation.verified=true`·`failures=[]`·`mismatch_reasons_is_list=true`·**`separate_record_required=true`·`separate_record_present=true`·`separate_lookup_state=SEPARATE_ROW_PRESENT`**·`separate_record_consistent=true`·`record_valid=true`·`execution_state_ok=true`·`record_execution_id_consistent=true`, `final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_content_verified=true`, `final_acceptance_transaction_committed=true`, `go_persistent_verification.ok=true`, 봉인·독립 비교 `all_match`; 정상 경로 최종 수용이 수용 계약에서도 유지됨), ⑨ **보존 835엔트리·사고 기록·경계**(835엔트리 / 40,035,901B `0/0/0`, 시험 구간 22:07:24~22:10:23 KST 179초 + 모든 R8 산출물 생성 **이후 마지막 단계** 최종 관측 `post-validation.json`(관측 22:11:34.976~22:11:35.564 KST, `observation_started_after_last_other_artifact=true`, `required_prior_validation_materials_ok=true`, `final_exit_success=true`) — `FINAL_835_POST_VALIDATION` 실측, 08:49 KST R2 R1 4파일 덮어쓰기 사고 기록 보존 + **R3·R4·R5·R6·R7·R8 신규 사고 0건**, R3 시작 시각 정오표 원본 무수정, R4 N06 정오표 R5 기록 유지, `d03_isolated`, 실제 제품 663건 0회·`NOT_RUN`, `approval_issued=false`·`REAL_EXECUTION_LAYER_READY=False`·`PRE_A=NOT_RUN`·`EXECUTION=BLOCKED`), ⑩ **회귀·추적 정합성**(교정 전 반례 4/4, 전체 시험 244/244(기존 238 ID 전원 보존 + R8 신규 6: `R8-FA-01~03`·`R8-REC-01`·`R8-OWN-01`·`R8-POST-01`), `trace-consistency-check.json` `all_consistent=true`, 요구 키 237개, 카운터 출처 4분류, `r8_post_confirm_faults_total=9`).
3. **회신 형식**: 기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라. 요약 JSON 블록에는 `finding_reassessment`(`REB8-N01`·`REB8-OBS-01`·`REB8-OBS-02`·`REB8-OBS-03` = 4항목), `test_verification`(244 시험 재검증 집계, `preserved_238_ids_preserved`), `pre_fix_repro_verification`(4건 재현 집계), `focus_reviews`(10개 핵심 검토 항목)를 포함해 주세요. 전체 형식은 이 문서 맨 끝 **「회신 형식 (요청)」** 절에 있습니다.
4. **GitHub 본문 접근 차단 시 병행 전달**: 이 문서나 `00-BRIDGE-01-R8-REPORT.md` 본문을 GitHub raw URL로 읽지 못하는 상황이면(`BLOCK`), HK가 게시본 38파일 전체를 담은 **단일 원문 번들**(`all38.zip`, 게시 파일과 바이트 동일)로 병행 전달할 수 있습니다. GitHub 접근이 가능하면 이 문서의 커밋 고정 raw URL을 기준으로 검토해 주세요.

이 요청은 **독립 기술 검토 의견 수집**용입니다. 승인 발급, 실제 제품 663건 실행, 운영 권한 확대, 게이트 상태 승격은 요청 범위가 아닙니다. R8 산출물은 **실제 실행 권한이 아니며**, 실제 제품 `663건`은 `NOT_RUN`(실행 0회), `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=False`, `PRE_A=NOT_RUN`, `EXECUTION=BLOCKED` 상태를 유지합니다.

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 hk가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다. `00-CASE-MANIFEST.json`의 `files[]`에도 파일별 `raw_url`과 `sha256`이 들어 있습니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-CASE-MANIFEST.json` (매니페스트) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r8-pilot-018/00-CASE-MANIFEST.json` |
| `01-REVIEW-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r8-pilot-018/01-REVIEW-REQUEST.md` |
| `SHA256SUMS.txt` (제어 2파일 + `bridge-01-r8/` 35파일 = 37줄 체크섬, 자기 제외 비순환, 37/37 OK) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r8-pilot-018/SHA256SUMS.txt` |

### 1.2 `bridge-01-r8/` — `IAAS-REAL-EXECUTION-BRIDGE-01-R8` 35파일 (원본 그대로, 2,332,973B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r8-pilot-018/bridge-01-r8/<경로>`

| 파일 | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `bridge-01-r8/00-BRIDGE-01-R8-REPORT.md` | 21,732 | `9fc1b7d85a9a8b2ebf4d2f127b0b9910c220653847b9cf0507ecac74adecf236` | R8 종합 보고서 (REB8-N01 Medium·OBS-01~03 Low 대응표·Astra 종결 조건 8항 대응·기존 238 ID 보존 및 기대값 명시 갱신·R8 신규 6건·교정 전 반례 4/4·244/244·보존 835 0/0/0·FINAL_835_POST_VALIDATION 최종 관측·final_exit_success·한계) |
| `bridge-01-r8/SHA256SUMS.txt` | 3,097 | `cec5c1e1b67e073f6a78d7d90e0f1bc04b3aa5af2313fe176f8609f190ee5802` | bridge-01-r8 34파일 체크섬 목록 (자기 제외, 비순환, 34/34 OK; 원본 그대로) |
| `bridge-01-r8/bridge_approval.py` | 78,122 | `d54f6ea960da6bf40049007c94d4914231ee77b714b3a17a23b7fe43598e8fa2` | R6-C 승인 검증기 (R8 변경 없음, 회귀 유지 — 동률 순번 계약·승인 연결 5사건 체인) |
| `bridge-01-r8/bridge_boundary.py` | 21,337 | `9b98167db298942f1f74536967408f3786328e26a154147d26886ade883909f9` | R8 출력/임시 루트·보호 목록 갱신 (R8 산출물·R8 임시 루트 포함, 835 대상) |
| `bridge-01-r8/bridge_command_pins.py` | 14,848 | `49d415741954430effb16e767229f7bec22ca43cc6e61dc7e04938ada1cea6cf` | R2-D 단일 신뢰 앵커 (R8 변경 없음, 회귀 유지) |
| `bridge-01-r8/bridge_dependency_manifest.py` | 27,206 | `068157611b5de4fa206e3d5f21ed516767173ca5f0568ebe28efa99eb7f8a874` | R8 의존성 매니페스트 빌더 (r8_execution_dependency_set·CB-FINAL 3집합·AST 9/관리 12·R2~R8 관계) |
| `bridge-01-r8/bridge_evidence.py` | 12,479 | `3727839aa963de5cc308e70b3073515dfbf802280193017f7d9b9ed943e08708` | 증거 조립·검증 (R8 변경 없음, 회귀 기준) |
| `bridge-01-r8/bridge_ledger.py` | 100,322 | `8dc4d3a2e07a66f5c1e6e1d6108074bf4f1aae1ada5a1603c7797b08a7d5f9f9` | R8-A/C 원장 (평가 범위 분리 evaluate_final_acceptance_state 단독 vs evaluate_final_acceptance_for_acceptance 수용 계약 require_separate_record=True·FINAL_ACCEPTANCE_EVALUATOR_SCOPES·SEPARATE_RECORD_REQUIRED_MISSING/NOT_OBJECT/CONTENT_MISMATCH·recover/verify_integrity 수용 계약·비객체 fas 구조화 미확정 응답·_read_separate_final_acceptance_row) |
| `bridge-01-r8/bridge_manifest_verify.py` | 15,329 | `f2ff083401a55e283c23a7b1853cd4022a74d4a0a06393913bd3ecc4035dd812` | R1-F 매니페스트 검증기 (R8 변경 없음, 회귀 유지) |
| `bridge-01-r8/bridge_output_guard.py` | 61,771 | `ed1d8ac05874639d0088e8094cae487828b6d09f4675d29202194ecfbe68e562` | R8-B 출력 루트 강제 가드 (guarded_replace_text text.encode를 os.open 이전으로 이동·FD 누수 0·R7 활성 앵커·FILE_OBJECT_CLEANUP_POLICY 대안 A fail-safe·EXIT_CODE_CONTRACT·R2 사고 기록·R3/R4 정오표 유지) |
| `bridge-01-r8/bridge_phase_evidence.py` | 35,017 | `23a1e0b53d1c594098ba09a955d12bd5ce3af0c5b6ab06308590623b28c6f807` | R6-C 사건 순번 계약 (R8 변경 없음, 회귀 유지) |
| `bridge-01-r8/bridge_pipeline.py` | 88,862 | `4413163ee9592360a08382db570391701e970b0975a33d3e22c41be486215432` | R8-A 파이프라인 (evaluate_final_acceptance_post_state가 evaluate_final_acceptance_for_acceptance 위임·별도 post_dump 확정 행 필수·R8_POST_CONFIRM_FAULTS 9종 — SEPARATE_ROW_ABSENT/FORMAT/DUMP_UNAVAILABLE 3종 신설) |
| `bridge-01-r8/bridge_precheck_guard.py` | 42,728 | `4395e87f93a2310bce768a34cb7ba91bba5fd9777904da9112b0a1776bcdf7c8` | R1-D 사전검사 완전성 (R8 변경 없음, 회귀 유지) |
| `bridge-01-r8/bridge_supervisor.py` | 50,078 | `e9625e6e6bad6f1ea2a2ceedc784e710fbb8529c8e0a8b9cbcbe55d4fbe8a39d` | R4-E Supervisor auto_rerun_allowed=false·approval_reuse_allowed=false 상시 (R8 변경 없음, 회귀 유지) |
| `bridge-01-r8/bridge_test_child.py` | 4,938 | `1131c37ab3b112a0f21f407a1ede8159ec61be3bb9cb0db7aa5021505ce9b0a7` | 합성 시험 자식 (제품 아님; R8 변경 없음, 회귀 기준) |
| `bridge-01-r8/build_execution_dependency_manifest.py` | 2,069 | `9b006d193348e8ba7d1ebaac2e9933cc544297e371ad5c8d3995116d74a5775b` | R8 의존성 매니페스트 빌더·자기검증 (guarded_create_text 전용 생성) |
| `bridge-01-r8/capture_r8_preservation_snapshot.py` | 14,812 | `05fe6f926efb11bdc78dbdcb929466e19868b498964e15378bb34f7934192075` | R8 보존 스냅샷 캡처 스크립트 (835 엔트리, guarded_create_text) |
| `bridge-01-r8/compare_r8_preservation.py` | 12,629 | `1cfae9c962dd9ffcb38969246853d7ae666b151ef92ea300b83d2f72528c58a4` | R8 보존 전후 대조 스크립트 (시험 구간 관측 22:07:24~22:10:23·단계 구분·claim_scope) |
| `bridge-01-r8/emit_synthetic_trial_artifact.py` | 9,288 | `d607970cc5411de820ef9a7f39959fb93988e9e079dfe9ef3f17e7a48984a681` | R8 합성 통합 1회 시험 산출물 생성 스크립트 |
| `bridge-01-r8/execution-input-manifest.json` | 27,190 | `e47b7529b51f172e4f36e971d0a2dd470068c3b3a6c0c18e4fa6777367260b70` | R8 최신 실행 의존성 매니페스트 (schema reb.r8.execution-input-manifest.1, AST 9 + 명시 3 = 12파일/525,831B, CB-FINAL 3집합, r8_correction_tool_set 8파일 TOOL_NOT_EXECUTION_INPUT) |
| `bridge-01-r8/final-validation.json` | 19,317 | `3421276f89d25da4b7904a3ab74f4a2e9f7c34cdb47730225361f1f0c86298b9` | 최종 검증 (전 파일 UTF-8·임시 잔존 0·보존 835 동일·시험 244/244·원본 20/20·R1 27/27·R2 31/31·R3 34/34·R4 34/34·R5 36/36·R6 34/34·R7 34/34, all_valid=true, issues=[], post-validation 전제 순서 검사, pending_after_this_file=true) |
| `bridge-01-r8/finalize_r8_validation.py` | 27,510 | `9cd4bf3cdfffa365c165e40ccfa4a28534b6458822020845d35186a991392eb7` | 최종 검증 스크립트 (guarded_create_text·OBS-01 관측 전제 순서 검사 POST_VALIDATION_EXISTS_BEFORE_FINALIZE_VIOLATES_OBS01_ORDER 내장) |
| `bridge-01-r8/post-validation.json` | 18,888 | `8efe1226163daf7924bb2fd81db8af818575572260461568613a7d467be56b9d` | 최종 835엔트리 별도 사후 대조 — 모든 R8 산출물 생성 후 마지막 관측 (FINAL_835_POST_VALIDATION, 관측 22:11:34.976~22:11:35.564 KST, 0/0/0, observation_started_after_last_other_artifact=true, all_identical=true, required_prior_validation_materials_ok=true, final_exit_success=true) |
| `bridge-01-r8/post_validate_r8.py` | 24,259 | `1a957519fbc8e4a332ee64395f4b57ac26398335fa2993e70ebaf35db5c5d943` | 최종 835 사후 대조 스크립트 (모든 R8 산출물 후 마지막 단계, _final_exit_decision 논리곱(all_identical AND 관측 순서 AND 필수 선행 검증 자료)·_required_prior_materials_status 9종·return 0 if final_exit_success else 1, guarded_create_text 전용 생성) |
| `bridge-01-r8/pre-fix-counterexamples-r8.json` | 6,953 | `c3a66eafe43acf59053a4d08c700a37d4dcfbeb8068bca2ef34400a160e1e08b` | 교정 전 반례 재현 4/4 결과 (REB8-N01·OBS-01~03, R7 35파일 34/34·aggregate 5f84f596…0508cd·R6~R1 핀 해시 일치, r7_originals_untouched=true) |
| `bridge-01-r8/preservation-after.json` | 306,980 | `706219878aa6a69270e7e70cdfe40cae2f84e28ba524728b9897c7e6b3b11e70` | 보존 대상 R8 작업 후 SHA-256 스냅샷 (835 엔트리) |
| `bridge-01-r8/preservation-before.json` | 306,979 | `b258608a7d2c228fa1e9b86d8b3772e4be2e875bb5fceb933c8ac520bb106f97` | 보존 대상 R8 작업 전 SHA-256 스냅샷 (835 엔트리) |
| `bridge-01-r8/preservation-comparison.json` | 12,610 | `0a4d76a9ae212c7227ddb1f4732c1374b3b8e659a38b767c36344f17925798f2` | 보존 전후 대조 결과 (835엔트리 40,035,901B, 0/0/0, observation_window 179초·claim_scope·단계 구분) |
| `bridge-01-r8/reproduce_r8_prefix_counterexamples.py` | 26,044 | `2ec109347effbe7e78a40f4b640a5264e0911c4e35d5a6dad79badf000cdeb1b` | 교정 전 반례 재현 스크립트 (R7 읽기 전용 import) |
| `bridge-01-r8/requirements-trace.json` | 51,809 | `2ea24ff64017ecffda64232ce53d1bd66ee3d5185407858bd7c0bc6272a3593b` | 요구사항↔시험 추적표 (요구 키 237개·시험 244건, REB8-N01·OBS-01~03·R8-* 포함) |
| `bridge-01-r8/run_bridge_r8_tests.py` | 533,747 | `1dc05c94531ba0eb68a069020f3ee5768c1f9f050f24fd438f257a985e591ba0` | 244 시험 실행기 (기존 238 + R8 6 FA/REC/OWN/POST, --output-root 가드, 감사 훅, 카운터 출처, R7-FA-05 실제 verify_integrity 검증 강화, OUT-09 rc 1 기대값 갱신) |
| `bridge-01-r8/synthetic-pipeline-trial.json` | 47,439 | `e0c5aed37f79eceb52cfcffcf7c2f3389ed0d1b8c2ba6d80625ec40b11999c36` | R8 합성 통합 파이프라인 1회 시험 요약·합성 증거·봉인 영수증·FINAL_ACCEPTANCE_CONFIRMED 기록·사후 재조회 수용 계약(require_separate_record=true) 상태 |
| `bridge-01-r8/test-log.txt` | 32,569 | `998c200893880ca8b35755d5434872f0a1ed8e29899b6028355febebf5e9edd7` | 244 시험 로그 (PASS/FAIL, 22:09:29~22:10:11 KST, R8-FA-01~03·R8-REC-01·R8-OWN-01·R8-POST-01 포함) |
| `bridge-01-r8/test-results.json` | 273,259 | `df6d866e6ff5937ba36f4fa8aae6075b2c54c020d1a7f9c62435e46bb88b902c` | 244/244 PASS · 0 FAIL 시험 결과 JSON (카운터 전부 0, counter_provenance 4분류, r8_new_tests 6, r8_post_confirm_faults 9, synthetic_only=true) |
| `bridge-01-r8/trace-consistency-check.json` | 756 | `43864fb6f591467469c5e84f3e92a6102b7f04c12def60f1dbfddb9b62c0cb84` | 추적 정합성 검사 (계획 244=결과 244=추적 244, preserved_238_ids_present, r8_new_ids_present, all_consistent=true) |

### 1.3 먼저 읽을 순서 (권장)

1. `bridge-01-r8/00-BRIDGE-01-R8-REPORT.md` — R8 종합 보고서 (`REB8-N01`·`OBS-01~03` 대응표·Astra 종결 조건 8항 대응·기존 238 ID 보존 및 기대값 명시 갱신·R8 신규 6건·교정 전 반례 4/4·244/244·보존 835 0/0/0·`FINAL_835_POST_VALIDATION` 최종 관측·`final_exit_success`·한계; 이 요청서 §5에 원문 그대로 수록)
2. `bridge-01-r8/pre-fix-counterexamples-r8.json` · `bridge-01-r8/synthetic-pipeline-trial.json` — 교정 전 반례 재현 4/4(R7 기준선 35파일/2,209,501B·34/34·aggregate `5f84f596…0508cd` 일치, R6 35파일 34/34·R5 37파일 36/36·R4 34/34·R3 34/34·R2 31/31·R1 27/27 해시 일치) · R8 합성 통합 파이프라인 1회 시험 요약·합성 증거·봉인 영수증·사후 재조회 수용 계약 상태
3. `bridge-01-r8/test-results.json` · `bridge-01-r8/test-log.txt` · `bridge-01-r8/requirements-trace.json` · `bridge-01-r8/trace-consistency-check.json` — 244/244 시험 결과·로그·추적표(요구 키 237개)·정합성 검사
4. `bridge-01-r8/bridge_ledger.py` · `bridge-01-r8/bridge_pipeline.py` — R8-A `evaluate_final_acceptance_state()`(단독 평가 범위, 기본 `require_separate_record=False`)·`evaluate_final_acceptance_for_acceptance()`(수용 계약 `require_separate_record=True`)·`FINAL_ACCEPTANCE_EVALUATOR_SCOPES`·`SEPARATE_RECORD_REQUIRED_MISSING`/`SEPARATE_RECORD_NOT_OBJECT`/`SEPARATE_RECORD_CONTENT_MISMATCH`·`_classify_separate_lookup()`·`recover()` 수용 계약·비객체 구조화 응답·`verify_integrity()` `_read_separate_final_acceptance_row()` 독립 재조회·`evaluate_final_acceptance_post_state()` 수용 계약 위임·`R8_POST_CONFIRM_FAULTS` 9종
5. `bridge-01-r8/bridge_output_guard.py` — R8-B `guarded_replace_text()` `text.encode` `os.open` 이전 이동(L973 < L976)·FD `try/finally`·R7 활성 작업 단위 앵커(`WorkUnitAnchor`·`_ACTIVE_WORK_UNIT_ANCHOR`·`activation_token`·`evaluate_work_unit_claim()`·`WORK_UNIT_ANCHOR_POLICY`)·`FILE_OBJECT_CLEANUP_POLICY` 대안 A(자동 삭제 없음·읽기 전용 `lstat` 관찰·`classify_cleanup_status()` 5상태)·`EXIT_CODE_CONTRACT`·`R2_WRITE_INCIDENT_RECORD`·`R3_START_TIME_ERRATA`·`R4_N06_COUNTEREXAMPLE_FIELD_ERRATA` 유지
6. `bridge-01-r8/post_validate_r8.py` · `bridge-01-r8/finalize_r8_validation.py` · `bridge-01-r8/compare_r8_preservation.py` · `bridge-01-r8/post-validation.json` · `bridge-01-r8/preservation-comparison.json` — R8-B `_final_exit_decision()` 논리곱·`_required_prior_materials_status()` 9종·`return 0 if final_exit_success else 1`·관측 전제 순서 검사·835 대조·최종 835 `FINAL_835_POST_VALIDATION` 관측(22:11:34.976~22:11:35.564 KST)
7. `bridge-01-r8/bridge_boundary.py` · `bridge-01-r8/bridge_dependency_manifest.py` · `bridge-01-r8/execution-input-manifest.json` — R8 경로·보호 목록(835), R8 의존성 매니페스트(schema `reb.r8.execution-input-manifest.1`, AST closure 9 + 명시 비-AST 3 = 관리 12파일 / 525,831B, CB-FINAL 3집합, `r3_dependency_relationship`의 R8 관계, `r8_correction_tool_set` 8파일 `TOOL_NOT_EXECUTION_INPUT`)
8. `bridge-01-r8/capture_r8_preservation_snapshot.py` · `bridge-01-r8/reproduce_r8_prefix_counterexamples.py` · `bridge-01-r8/run_bridge_r8_tests.py` · `bridge-01-r8/emit_synthetic_trial_artifact.py` · `bridge-01-r8/build_execution_dependency_manifest.py` · `bridge-01-r8/final-validation.json` · `bridge-01-r8/preservation-before.json` · `bridge-01-r8/preservation-after.json` · `bridge-01-r8/SHA256SUMS.txt` — 835 스냅샷·교정 전 반례 재현기·244 시험 실행기·산출물 빌더·최종 검증(관측 전제 순서 검사 내장, `pending_after_this_file=true`)·원본 체크섬(34/34 OK)
9. `bridge-01-r8/bridge_approval.py` · `bridge-01-r8/bridge_command_pins.py` · `bridge-01-r8/bridge_evidence.py` · `bridge-01-r8/bridge_manifest_verify.py` · `bridge-01-r8/bridge_phase_evidence.py` · `bridge-01-r8/bridge_precheck_guard.py` · `bridge-01-r8/bridge_supervisor.py` · `bridge-01-r8/bridge_test_child.py` — R1/R2/R4/R6 코드 유지(8파일, R7·R8 무변경, 회귀 기준)

> 참고: R7 기준선 35파일은 직전 게시물 `iaas-bridge-01-r7-pilot-017/`(커밋 `9860f0dbe41194bc2f763f32340b2b53d5f85329`)의 `bridge-01-r7/`에, R6 기준선 35파일은 `iaas-bridge-01-r6-pilot-016/`(커밋 `1ab1a83d3ce99cc60be1da25980cbe36a8fd94a1`)의 `bridge-01-r6/`에, R5 기준선 37파일은 `iaas-bridge-01-r5-pilot-015/`(커밋 `b7bcbc0f35e047aa045d16ffeb8e8bb48d13fdfb`)의 `bridge-01-r5/`에, R4 기준선 35파일은 `iaas-bridge-01-r4-pilot-014/`(커밋 `a5ca83bafc0114a5dc1514fa08c642cdf176cada`)의 `bridge-01-r4/`에, R3 기준선 35파일은 `iaas-bridge-01-r3-pilot-013/`(커밋 `168c6ab607967c41d6028732e1d30f0ca11fcf72`)의 `bridge-01-r3/`에, R2 기준선 32파일은 `iaas-bridge-01-r2-pilot-012/`(커밋 `344143b46c63f3def206c5ed190008d0cd5a9b26`)의 `bridge-01-r2/`에, R1 기준선 28파일은 `iaas-bridge-01-r1-pilot-011/`(커밋 `16bcc23daa001e413aee335889c8159c67b05054`)의 `bridge-01-r1/`에 원본 그대로 공개되어 있습니다(raw URL 템플릿 `https://raw.githubusercontent.com/rhk103/DART-/<해당 커밋>/<폴더>/bridge-01-r{k}/<경로>`). 원본 `IAAS-REAL-EXECUTION-BRIDGE-01`(21파일)은 공개 게시되어 있지 않으며 초기 검토는 첨부 번들로 제출됐습니다. R8 폴더에는 R8 산출물 35파일만 있습니다. 이전 `iaas-*` 폴더는 무수정 보존입니다.

## 2. 재검토 체크리스트 (`IAAS-REAL-EXECUTION-BRIDGE-01-R8`)

아래 각 지적에 대해 **R8 교정이 결함 원인을 실제로 제거했는지**를 원문 코드·JSON·문서 기준으로 독립 확인해 주세요. 각 항목 판정은 `CLOSED` / `PARTIAL` / `OPEN` / `NOT_VERIFIED` 중 하나로 주세요.

### 2.1 Handover v14.8 신규 결함·관찰 4건 해소 확인 (`REB8-N01` Medium 유일 차단 · `REB8-OBS-01`·`REB8-OBS-02`·`REB8-OBS-03` Low)

| ID | 심각도 | v14.8 지적(요지) | R8 교정 위치 | 확인 포인트 (시험) |
|---|---|---|---|---|
| **REB8-N01** | Medium (유일 차단) | 공통 평가기 `evaluate_final_acceptance_state()`가 `separate_record is None`일 때 별도 확정 행 비교를 **건너뛰었다**. 정상 형식의 확정 상태와 별도 조회 기록 부재가 동시에 발생하면 `recover()`가 `completion_accepted=True`·`ALREADY_COMPLETED_REFUSE_RERUN`으로 최종 수용을 허용했고, 파이프라인 사후 평가기와 무결성 평가기도 별도 행 없이 `verified=True`를 반환할 수 있었다. 평가기 단독 사용과 실제 수용용 필수 별도 조회를 구분하고, 후자에서는 명시적 존재와 일치를 강제해야 한다 | R8-A · `bridge_ledger.py`, `bridge_pipeline.py` | **평가 범위 분리**: `evaluate_final_acceptance_state(..., require_separate_record=False, separate_lookup_state=None)`(L237) = 기본 순수 평가기 단독 사용 범위, `FINAL_ACCEPTANCE_EVALUATOR_SCOPES`(L222)에 두 범위 기계 선언, **확정 수용용 계약** `evaluate_final_acceptance_for_acceptance()`(L413, `require_separate_record=True`) 신설 — 실제 수용 소비자 **`recover()`**(L1310)·**`verify_integrity()`**(L1582)·**파이프라인 사후 재조회 `evaluate_final_acceptance_post_state()`**(`bridge_pipeline.py` L77) 전부 이 계약 사용. 별도 조회 결과 `None`(행 부재·조회 전체 부재)이면 검사 생략이 아니라 **명시적 실패 `SEPARATE_RECORD_REQUIRED_MISSING`**; 비객체면 **형식 오류 `SEPARATE_RECORD_NOT_OBJECT`**(내용 불일치와 구분); 객체면 **전 필드 일치**(`FINAL_ACCEPTANCE_RECORD_FIELDS`(L203) ∪ 양쪽의 모든 키) 강제하고 하나라도 다르면 **`SEPARATE_RECORD_CONTENT_MISMATCH:<필드>`**로 거절. `separate_record_consistent=True` + 명시적 존재가 `verified=True`의 필수 조건. 조회 상태(`SEPARATE_ROW_PRESENT`/`SEPARATE_ROW_ABSENT`/`SEPARATE_LOOKUP_UNAVAILABLE`/`SEPARATE_LOOKUP_NOT_OBJECT`/`SEPARATE_ROW_FORMAT_ERROR`, L219)를 결과에 그대로 기록. **`recover()`**: `_classify_separate_lookup()`(L428)으로 별도 조회(`get()`)를 분류(조회 예외도 구조화된 결측 증거), 수용 계약 평가 실패 시 기존 커밋 기록은 보존하되 현재 수용을 거절 — `record_present=True` + 정상 주 사유인데 수용 계약만 실패한 경우 별도 분기로 `reason_code` ∈ {`SEPARATE_RECORD_REQUIRED_MISSING`/`SEPARATE_RECORD_FORMAT_ERROR`/`SEPARATE_RECORD_CONTENT_MISMATCH`}, `reason_class` ∈ {`SEPARATE_RECORD_EVIDENCE_MISSING`/`SEPARATE_RECORD_FORMAT_ERROR`/`RECORD_CONTENT_MISMATCH`}, `operator_followup=INDEPENDENT_SEPARATE_RECORD_LOOKUP_REQUIRED`, `auto_resume_allowed=False`·`auto_rerun_allowed=False`·`approval_reuse_allowed=False`·`independent_reverification_required=True`. **`verify_integrity()`**: `_read_separate_final_acceptance_row()`(L1571)로 **독립적인 별도 재조회** 후 동일 수용 계약 평가 — 별도 행이 없으면 `FINAL_ACCEPTANCE_RECORD_BINDING_MISMATCH:<id>`와 함께 **`SEPARATE_RECORD_REQUIRED_MISSING:<id>`** 이슈, 형식 오류면 `SEPARATE_RECORD_FORMAT_ERROR:<id>`. **파이프라인**: 별도 행 없음(`SEPARATE_ROW_ABSENT`)·형식 오류(`SEPARATE_ROW_FORMAT_ERROR`)·덤프 자체 부재(`SEPARATE_LOOKUP_UNAVAILABLE`) 시 `final_acceptance_confirmed=False`·`POST_COMMIT_REREAD_MISMATCH`(덤프 부재 시 `post_commit_dump_unavailable=True`)로 거절하고 커밋 기록(`final_acceptance_transaction_committed=True`)은 보존; 시험 전용 fault 3종 신설 — `FINAL_ACCEPTANCE_POST_CONFIRM_SEPARATE_ROW_ABSENT`·`…SEPARATE_ROW_FORMAT`·`…DUMP_UNAVAILABLE`(`R8_POST_CONFIRM_FAULTS` 9종, L177). 시험 **R8-FA-01**~**R8-FA-03** |
| REB8-OBS-01 | Low(비차단) | `guarded_replace_text()`가 교체 대상 파일 FD를 먼저 `os.open` 한 뒤 `data = text.encode(encoding)`을 FD 종료 `try/finally` 진입 이전에 수행 → 지원하지 않는 인코딩/변환 불가 문자열 예외 시 FD가 닫히지 않았다(교정 전 반례에서 `UnicodeEncodeError`·`LookupError` 각각 FD 1개 누수 재현) | R8-B · `bridge_output_guard.py` | `data = text.encode(encoding)`(L973)을 **`os.open`(L976) 이전**으로 이동해 인코딩 실패 시 FD 자체가 열리지 않는다(내용·inode 무변경). FD가 열린 직후부터는 신원 검증·쓰기·`fsync`·예외 전 경로가 하나의 `try/finally` 안에 있어 모든 종료 경로에서 FD가 닫힌다. 시험 **R8-OWN-01**이 세 가지 인코딩 실패(ASCII 변환 불가 2종·미지 코덱 1종)에서 **FD 누수 0**, 내용·inode 불변, 실패 후 정상 교체 가능, 그리고 정적 순서(`text.encode` 위치 < `os.open` 위치)를 확인 |
| REB8-OBS-02 | Low(비차단) | `post_validate_r7.py`의 종료 코드는 `return 0 if out[\"all_identical\"] else 1`로 내용 동일성만 보았다. 관측 순서 위반과 `final-validation.json` 부재/불통과는 기록만 되고 종료 코드에 반영되지 않았다(교정 전 반례에서 두 조건 모두 위반인데 rc 0 반환 재현) | R8-B · `post_validate_r8.py` | `_final_exit_decision(all_identical, observation_started_after_last_other_artifact, required_materials_ok)`(L226)로 **세 조건의 논리곱**을 종료 성공으로 정의하고 `return 0 if final_exit_success else 1`(L422). `_required_prior_materials_status()`(L134)가 필수 선행 검증 자료 9종(`final-validation.json` — 존재 + `all_valid=true` + `issues=[]`, `test-results.json`, `requirements-trace.json`, `trace-consistency-check.json`, `pre-fix-counterexamples-r8.json`, `synthetic-pipeline-trial.json`, `execution-input-manifest.json`, `preservation-comparison.json`, `00-BRIDGE-01-R8-REPORT.md`)의 존재·성공 판정. 내용 동일성(`content_identity_result`)과 관측 절차 정상성(`observation_procedure_result`)은 별도 결과로 기록하되 최종 성공은 양쪽(그리고 선행 자료) 모두 충족일 때만. 시험 **R8-POST-01**이 8조합 진리표·가짜 선행 자료 디렉터리 3형태(부재/`all_valid=false`/전건 성공)·정적 종료문을 검증; 실제 `post-validation.json`은 `final_exit_success=true`, `exit_code=0` |
| REB8-OBS-03 | Low(비차단) | `recover()`가 평가 실패 후 `fas.get(\"record_present\")`를 비객체 `fas`(None/list/str/int)에 직접 호출해 `AttributeError`로 중단됐다(교정 전 반례에서 재현). 또한 `R7-FA-05` 시험은 주석에서 integrity 언급을 했지만 `verify_integrity()`를 실제로 호출하지 않았다(보증 범위 과대) | R8-B · `bridge_ledger.py`, `run_bridge_r8_tests.py` | `recover()`는 `isinstance(fas, dict)` 확인 후 아니면 `.get()` 없이 구조화된 미확정 응답 반환 — `action=COMPLETED_FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION`, `final_acceptance_state_not_object=True`, `final_acceptance_state_type=<타입명>`, `final_acceptance_evaluation_failures=[\"EVALUATION_INPUT_NOT_OBJECT\", …]`, `reason_code=reason_class=FINAL_ACCEPTANCE_STATE_FORMAT_ERROR`, 수용 거절·재실행/재사용 금지·독립 재검증 요구. 별도 조회(`get()`) 예외도 구조화된 결측 증거(`SEPARATE_LOOKUP_UNAVAILABLE` + `final_acceptance_separate_lookup_error`)로 반환. 시험 **R8-REC-01**이 None/list/str/int 4형태와 조회 예외를 검증. **`R7-FA-05`**(ID 보존)의 주석·설명을 실제 검사 범위에 맞추고 **`verify_integrity()`를 실제로 호출**하도록 강화 — 정상 원장 `ok=True` → 실행 행 결합 변조(`executions.evidence_sha256`) 후 `ok=False`(`FINAL_ACCEPTANCE_RECORD_BINDING_MISMATCH`) → 복원 후 `ok=True`; 단독 평가기 범위(`verified=True`, 비수용 판정)와 등가 별도 행이 있는 수용 계약(`verified=True`)을 분리해 확인 |

### 2.2 R8 교정 트랙 대응 (Astra Round 8 권고 `R8-A`·`R8-B`·`R8-C` 기준)

| 트랙 | 범위 | 구현/교정 파일 | 종료 조건 충족 근거 |
|---|---|---|---|
| R8-A | 별도 확정 행 필수성·회복·무결성 평가 통일 (`REB8-N01`) | `bridge_ledger.py`, `bridge_pipeline.py` | `evaluate_final_acceptance_state()` 단독 범위(기본) vs `evaluate_final_acceptance_for_acceptance()` 수용 계약(`require_separate_record=True`) 분리·`FINAL_ACCEPTANCE_EVALUATOR_SCOPES` 선언, 수용 소비자 3곳(`recover()`·`verify_integrity()`·`evaluate_final_acceptance_post_state()`) 전부 수용 계약 사용, `None`→`SEPARATE_RECORD_REQUIRED_MISSING`(생략 없음)·비객체→`SEPARATE_RECORD_NOT_OBJECT`·전 필드 일치 강제·`SEPARATE_RECORD_CONTENT_MISMATCH:<필드>`, 조회 상태 5종 기록, `_classify_separate_lookup()`, `_read_separate_final_acceptance_row()` 독립 재조회, 파이프라인 fault 3종 신설(총 9종), `R8-FA-01~03` |
| R8-B | FD 인코딩 예외·관측 종료 코드·비객체 회복 처리 (`REB8-OBS-01`·`REB8-OBS-02`·`REB8-OBS-03`) | `bridge_output_guard.py`, `post_validate_r8.py`, `bridge_ledger.py`, `run_bridge_r8_tests.py` | `guarded_replace_text()` `text.encode` `os.open` 이전 이동(L973 < L976)·단일 `try/finally` FD 종결, `post_validate_r8.py` `_final_exit_decision()` 논리곱·`_required_prior_materials_status()` 9종·`return 0 if final_exit_success else 1`, `recover()` 비객체 4형태 구조화 미확정 응답·조회 예외 `SEPARATE_LOOKUP_UNAVAILABLE`, `R7-FA-05` 실제 `verify_integrity()` 호출 강화, `R8-OWN-01`·`R8-POST-01`·`R8-REC-01` |
| R8-C | 기존 회귀 238 보존·표적 시험 6·보존 835·합성 통합 trial | `run_bridge_r8_tests.py`, `reproduce_r8_prefix_counterexamples.py`, `capture_r8_preservation_snapshot.py`, `compare_r8_preservation.py`, `finalize_r8_validation.py`, `emit_synthetic_trial_artifact.py`, `build_execution_dependency_manifest.py`, `bridge_boundary.py`, `bridge_dependency_manifest.py` | 기존 238 ID 전원 보존 + R8 신규 6(`R8-FA-01~03`·`R8-REC-01`·`R8-OWN-01`·`R8-POST-01`) = **244/244 PASS**, 교정 전 반례 **4/4 재현**, 보존 **835엔트리 / 40,035,901B `0/0/0`**(시험 구간 179초 + `FINAL_835_POST_VALIDATION` 최종 관측), R8 합성 통합 trial `COMPLETED`/`SYNTHETIC_VALIDATION_PASS`, 의존성 매니페스트 12파일 525,831B |

### 2.3 교정 전(pre-fix) 반례 재현 확인 (`pre-fix-counterexamples-r8.json`)

R7 기준선 `/workspace/downloads/iaas-real-execution-bridge-01-r7/`(35파일, 2,209,501B, `SHA256SUMS.txt` **34/34 일치**·sha256 `8aed28a8a12e4e15e671f42355a44e914b1e407315d6039198845eb3e7fb18df`·aggregate `5f84f596b096a3efbf7ecdc184e4f4119fbeb2570bf4a64b63967f1f510508cd` 일치·읽기 전용 import/열람, 1바이트도 변경 없음)와 R6 기준선(`34/34 일치`), R5 기준선(`36/36 일치`), R4 기준선(`34/34 일치`), R3 기준선(`34/34 일치`), R2 기준선(`31/31 일치`), R1 기준선(`27/27 일치`)에서 **4건 전부 재현**(`counterexample_count=4`, `defect_reproduced_count=4`, `all_defects_reproduced=true`, `r7_originals_untouched=true`, `prefix_temp_root_residue=0`, `generated_at_kst=2026-12-30T22:10:23+09:00`):

| ID | 심각도 | 관측값(R7 코드·산출물) |
|---|---|---|
| **REB8-N01** | Medium | R7 평가기 `separate_record=None` → `verified=True`(일치 `None`), R7 파이프라인 사후 평가기가 별도 행 없이 `verified=True`, R7 `recover()`가 `final_acceptance=None` 덤프에서도 `ALREADY_COMPLETED_REFUSE_RERUN`·`completion_accepted=True`·`final_acceptance_confirmed=True` 반환(`evaluation_failures=[]`) |
| **REB8-OBS-01** | Low | R7 `guarded_replace_text`에서 ASCII 변환 불가 문자열 → `UnicodeEncodeError`, FD 4→5(1개 누수); 미지 코덱 → `LookupError`, FD 5→6(1개 누수); 내용(`ORIGINAL-R7-CONTENT`)·inode 불변 |
| **REB8-OBS-02** | Low | R7 `post_validate_r7.py`를 관측 순서 위반(`observation_started_after_last_other_artifact=False` — 미래 mtime 산출물)·`final-validation.json` 부재(`present=False`) 상태에서 실행 → `all_identical=True`인데 **rc 0** 반환(`r7_source_exit_is_all_identical_only=true`) |
| **REB8-OBS-03** | Low | R7 `recover()`에 비객체 `fas`(None/list) → `AttributeError: 'NoneType'/'list' object has no attribute 'get'`; R7 `t_R7_FA05` 주석에 integrity 언급 있으나 `verify_integrity` 호출 없음(`r7_fa05_calls_verify_integrity=false`) |

교정 후 동일 입력은 `test-results.json`의 `R8-FA-01~03`·`R8-REC-01`·`R8-OWN-01`·`R8-POST-01`에서 전부 거절·형식 구분·구조화 응답·FD 누수 0·종료 논리곱으로 뒤집힘을 확인해 주세요.

### 2.4 합성 전용 통합 파이프라인 확인 (R8)

단일 흐름: **PRE-A 원문(승인 전) → 승인 원문(PRE-A digest) → 사전검사 → 합성 원장(REQUESTED→VALIDATED→AUTHORIZED→소비→dispatch) → Supervisor gate(PRE_GO_GATES_VERIFIED → SPAWN_GATE_CONFIRMED → GO → mark_running+GO_SENT → 원장 재조회 영속 검증) → 합성 자식 → 결과 캡처 → 증거 생성·디스크 재독해·재검증 → 독립 비교 → 봉인 영수증 → VERIFIED → 최종 사전검증 → COMPLETED → `confirm_final_acceptance()`(FINAL_ACCEPTANCE_CONFIRMED 행+이벤트 단일 트랜잭션) → 사후 재조회(`evaluate_final_acceptance_post_state()` R8 수용 계약 위임·`verified=true`·`failures=[]`·`separate_record_required=true`·`separate_lookup_state=SEPARATE_ROW_PRESENT`, `POST_COMMIT_REREAD_VERIFIED`)**.

- `synthetic-pipeline-trial.json`(독립 1회 시험): `execution_id=EXEC-SYNTH-TRIAL-R7`, `approval_record_id=SYNTH-TRIAL-APPROVAL-R7`(합성, 실제 발급 아님), `mode=SYNTHETIC_TEST`, `synthetic_only=true`, `real_execution=false`, `approval_issued=false`, `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `ledger_states=[REQUESTED, VALIDATED, AUTHORIZED, DISPATCH_MARKED, RUNNING, RESULT_CAPTURED, VERIFIED, COMPLETED]`, `pre_completion_verification.confirmed=true`, `final_acceptance_confirmed=true`, `final_acceptance_confirmation_recorded=true`, `final_acceptance_transaction_committed=true`, `final_acceptance_post_commit_reread_verified=true`, `final_acceptance_content_verified=true`, `final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_post_read_evaluation.verified=true`·`confirmed=true`·`failures=[]`·`mismatch_reasons=[]`·`mismatch_reasons_is_list=true`·`separate_record_required=true`·`separate_record_present=true`·`separate_lookup_state=SEPARATE_ROW_PRESENT`·`separate_record_consistent=true`·`record_valid=true`·`execution_state_ok=true`·`record_execution_id_consistent=true`·`record_field_diffs=[]`, `final_acceptance_post_state.confirmed=true`(checks 4/4: `execution_row_binding`, `completion_event_sealed_receipt_recorded`, `sealed_receipt_matches_completion_event`, `confirmation_event_seq_bound`), `ledger_events` 11개(`APPROVAL_CONSUMED`…`EXECUTION_COMPLETED`, **`FINAL_ACCEPTANCE_CONFIRMED`**), `final_acceptance_record`(`confirmation_event_seq=11`, `confirmed_at_utc=2026-12-30T13:10:28.364385Z`), `supervisor_result.go_persistent_verification.ok=true`, `auto_rerun_allowed=false`, `approval_reuse_allowed=false`, 증거 `final_trust_verdict=PASS`, `generated_equals_disk_bytes=true`, `disk_evidence_revalidated=true`, 독립 비교 `all_match`; 증거 sha256 `9522a30093830d9afc04767eeb2ffe4203db54b112635334c5a27897678f8a33`(11,375B), 결과 sha256 `7b9fdd63198926071ada5261c39c8da32a70d366f785e857e615d14f27b9593b`(136B), 봉인 영수증 sha256 `d53c6e461f8c9822d505950c2d171a3f6c791b38ce8d5a3398f90c7050e9de39`, 명령 핀 sha256 `54be792a69276cc7b22c456da9d61a24b7dabd0bf0a21545dfcb95f1cac80617`, 승인 sha256 `1fba44e7f932bedbeafa62d99b8e0a050b55aa51f3e19f52919d09a6a91bc999`, PRE-A 증거 sha256 `2a6d750b9627dcfccceef5092c5d754e7b5c7ab9313871039327f6df8d64f7f6`.
- R8 교정 경로 확인: 별도 확정 행 부재·형식 오류·내용 불일치 거절과 회복·무결성·파이프라인 3자 동일 수용 계약(`R8-FA-01~03`) / 비객체 회복 구조화 응답·조회 예외(`R8-REC-01`) / 인코딩 실패 FD 누수 0(`R8-OWN-01`) / 종료 결정 논리곱(`R8-POST-01`) / `R7-FA-05` 실제 무결성 검증.
- `run_real_execution_request()` — `REAL_EXECUTION_LAYER_READY=False` 모듈 상수로 **영구 BLOCKED**, 실제 실행 0(`RI-01`). 실제 dispatch 허용값 생성 0건.

### 2.5 핵심 검토 항목 10가지 (`focus_reviews`)

회신 JSON의 `focus_reviews` 객체에 아래 **10개 키**로 각각 `{verdict, summary, evidence_ref}`를 적어 주세요.

| 키 | 검토 대상 | 확인 요청 사항 |
|---|---|---|
| `separate_record_acceptance_contract_review` | R8-A · `REB8-N01` | `bridge_ledger.evaluate_final_acceptance_state()`(L237) 단독 평가 범위(기본 `require_separate_record=False`) vs `evaluate_final_acceptance_for_acceptance()`(L413, `require_separate_record=True`) 수용 계약 분리·`FINAL_ACCEPTANCE_EVALUATOR_SCOPES`(L222) 선언·수용 소비자 3곳(`recover()` L1310·`verify_integrity()` L1582·`bridge_pipeline.evaluate_final_acceptance_post_state()` L77) 전부 수용 계약 사용·`None`→`SEPARATE_RECORD_REQUIRED_MISSING`(생략 금지)·비객체→`SEPARATE_RECORD_NOT_OBJECT`·전 필드 일치(`FINAL_ACCEPTANCE_RECORD_FIELDS` ∪ 양쪽 모든 키) 강제·불일치 `SEPARATE_RECORD_CONTENT_MISMATCH:<필드>`·조회 상태 5종(L219)·`_classify_separate_lookup()`(L428) 조회 예외 포함 분류·`recover()` 실패 시 커밋 기록 보존·수용 거절·`reason_code`/`reason_class`/`operator_followup=INDEPENDENT_SEPARATE_RECORD_LOOKUP_REQUIRED`·`auto_resume_allowed=False`·`auto_rerun_allowed=False`·`approval_reuse_allowed=False`·`independent_reverification_required=True`·`_read_separate_final_acceptance_row()`(L1571) 독립 재조회·`SEPARATE_RECORD_REQUIRED_MISSING:<id>`/`SEPARATE_RECORD_FORMAT_ERROR:<id>` 이슈·파이프라인 fault 3종 신설(`R8_POST_CONFIRM_FAULTS` 9종)·`R8-FA-01~03` |
| `encode_before_open_fd_lifecycle_review` | R8-B · `REB8-OBS-01` | `bridge_output_guard.guarded_replace_text()`(L900) `data = text.encode(encoding)`(L973) < `fd = os.open(p, flags)`(L976) 정적 순서·인코딩 실패 시 FD 미개방(내용·inode 무변경)·개방 직후부터 단일 `try/finally`로 신원 검증·쓰기·`fsync`·예외 전 경로 FD 종결·`R8-OWN-01`(인코딩 실패 3종: ASCII 변환 불가 2 + 미지 코덱 1, FD 누수 0, 내용·inode 불변, 이후 정상 교체, 정적 순서 확인) |
| `final_exit_decision_conjunction_review` | R8-B · `REB8-OBS-02` | `post_validate_r8.py` `_final_exit_decision()`(L226) `all_identical` ∧ `observation_started_after_last_other_artifact` ∧ `required_materials_ok` 논리곱·`return 0 if final_exit_success else 1`(L422)·`_required_prior_materials_status()`(L134) 9종(`final-validation.json` 존재+`all_valid=true`+`issues=[]` 포함)·`content_identity_result`와 `observation_procedure_result` 별도 기록·`R8-POST-01` 8조합 진리표·가짜 선행 자료 디렉터리 3형태·정적 종료문·실제 `post-validation.json` `final_exit_success=true`·`exit_code=0` |
| `non_object_recover_structured_response_review` | R8-B · `REB8-OBS-03` | `recover()` `isinstance(fas, dict)` 방어·비객체(None/list/str/int)에서 `.get()` 미호출·`action=COMPLETED_FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION`·`final_acceptance_state_not_object=True`·`final_acceptance_state_type`·`final_acceptance_evaluation_failures`의 `EVALUATION_INPUT_NOT_OBJECT`·`reason_code=reason_class=FINAL_ACCEPTANCE_STATE_FORMAT_ERROR`·수용 거절·재실행/재사용 금지·독립 재검증 요구·별도 조회 예외 시 `SEPARATE_LOOKUP_UNAVAILABLE` + `final_acceptance_separate_lookup_error`·`R8-REC-01` |
| `fa05_real_integrity_verification_review` | R8-B · `REB8-OBS-03` · `R7-FA-05` | `R7-FA-05`(ID 보존)가 `verify_integrity()`를 **실제 호출** — 정상 원장 `ok=True` → 실행 행 결합 변조(`executions.evidence_sha256`) 후 `ok=False`(`FINAL_ACCEPTANCE_RECORD_BINDING_MISMATCH`) → 복원 후 `ok=True`; 주석·설명이 실제 검사 범위와 일치; 단독 평가기 범위(`verified=True`, 비수용)와 등가 별도 행 수용 계약(`verified=True`) 분리 확인 |
| `expectation_revision_transparency_review` | R8 · 기대값·설명 갱신 | 기존 238개 ID 전원 유지·R8 의미 변경 기대값 갱신 공개(`OUT-09` rc 1·`OUT-15` R7 기준선 보호·`R7-OWN-03` `TEST_FIXTURE_OUTSIDE_R8_TMP_ROOT`·`R7-FA-05`·`R7-POST-01`), 설명·수치 갱신(`TR-04`·`OUT-01`·`POST-01`·`POST-05`), 보고서 §2·`test-results.json`·`requirements-trace.json` 대조 |
| `prior_invariant_retention_review` | R7·R5·R6 계약 유지 | REB7-N01 활성 작업 단위 앵커(`WorkUnitAnchor`·`_ACTIVE_WORK_UNIT_ANCHOR`·`activation_token`·`evaluate_work_unit_claim()` CLAIM ONLY·`WORK_UNIT_ANCHOR_POLICY`)·REB7-N02 대안 A fail-safe(`FILE_OBJECT_CLEANUP_POLICY`·`delete_mechanism=NONE — NO_RENAME_NO_UNLINK_NO_CHMOD`·`PRESERVED_UNCERTAIN`/`DELETE_NOT_ATTEMPTED`·읽기 전용 `lstat` 관찰·`classify_cleanup_status()` 5상태) 유지, R5 4항목 확정 행 교차검증·승인 연결 5사건 체인·동률 증명·`recover()`/`verify_integrity()` 동일 판정·`auto_rerun_allowed=false`·`approval_reuse_allowed=false`·영속 GO 검증·`exit 0/2/78` 계약·R4 N06 정오표 R5 기록 유지(R4 원본 무수정)·R3 시작 시각 정오표 13:01:15→13:01:11 KST 원본 무수정 보존·R6 계약(소유권 레지스트리·사후 재조회 내용 검증 분리·회복 사유 전파·사건 순번 계약) 유지 |
| `synthetic_pipeline_r8_review` | R8 · `RI-01~10` · `synthetic-pipeline-trial.json` | 수용 계약 위임 경로·`execution_id=EXEC-SYNTH-TRIAL-R7`·`final_state=COMPLETED`·`decision=SYNTHETIC_VALIDATION_PASS`·`pre_completion_verification.confirmed=true`·`final_acceptance_confirmed=true`·`final_acceptance_confirmation_recorded=true`·`final_acceptance_transaction_committed=true`·`final_acceptance_post_commit_reread_verified=true`·`final_acceptance_content_verified=true`·`final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`·`final_acceptance_post_read_evaluation.verified=true`·`failures=[]`·`mismatch_reasons_is_list=true`·`separate_record_required=true`·`separate_record_present=true`·`separate_lookup_state=SEPARATE_ROW_PRESENT`·`separate_record_consistent=true`·`record_valid=true`·`execution_state_ok=true`·`final_acceptance_post_state.confirmed=true`(checks 4/4)·`ledger_events` 마지막 `FINAL_ACCEPTANCE_CONFIRMED`(seq 11)·`final_acceptance_record` 해시 5종 바인딩·`go_persistent_verification.ok=true`·`final_trust_verdict=PASS`·`generated_equals_disk_bytes=true`·`disk_evidence_revalidated=true`·독립 비교·`synthetic_only=true`·`real_execution=false`·`approval_issued=false`·실제 진입 영구 차단 |
| `preservation_835_and_incident_record_review` | 835 보존·사고 기록·경계 | `preservation-comparison.json` 관리상 합계 **835엔트리 / 40,035,901B** `changed/missing/added=0/0/0`(기존 598 27,956,627B·R1 28 1,098,989B·R2 32 1,403,369B·R3 35 1,616,811B·R4 35 1,782,078B·R5 37 1,908,761B·R6 35 2,059,765B·R7 35 2,209,501B 각각 identical), 시험 구간 22:07:24~22:10:23 KST(179초), `post-validation.json`(`FINAL_835_POST_VALIDATION`, `REB7-OBS-01`+`REB8-OBS-02`) 835/835 `0/0/0`·after_total_835 `{835, 40,035,901}`·관측 22:11:34.976~22:11:35.564 KST·`observation_started_after_last_other_artifact=true`·`required_prior_validation_materials_ok=true`·`final_exit_success=true`, `claim_scope.proven_whole_period_no_change_warranty=false`, `final-validation.json` `all_valid=true`·`issues=[]`, 원본 bridge-01 20/20·R1 27/27·R2 31/31·R3 34/34·R4 34/34·R5 36/36·R6 34/34·R7 34/34, R2 08:49 KST R1 4파일 덮어쓰기 사고 기록 보존(`R2_WRITE_INCIDENT_RECORD`, `original_write_prohibition_complied=false`)·**R3/R4/R5/R6/R7/R8 신규 사고 0건**, `d03_isolated=true`, `/workspace/dart` 무변경, 실제 제품 663건 0회, 추가 비용 `$0`, `approval_issued=false`·`REAL_EXECUTION_LAYER_READY=False`·`PRE_A=NOT_RUN`·`EXECUTION=BLOCKED` |
| `regression_and_trace_consistency_review` | 시험 244·추적·기대값 갱신 | `test-results.json` **244/244 PASS / 0 FAIL**, `preserved_221_ids_preserved=true`·`preserved_238_ids_preserved=true`(레거시 66·102·130·164·190·204·221·238 전원 보존), `registered_ids_match_plan=true`, R8 신규 6(`R8-FA-01~03`·`R8-REC-01`·`R8-OWN-01`·`R8-POST-01`), `r8_post_confirm_faults_total=9`, 기대값·설명 갱신 내역, `trace-consistency-check.json` `all_consistent=true`·`plan_equals_results=true`·`results_equals_trace=true`·`preserved_238_ids_present=true`·`r8_new_ids_present=true`·`missing_requirement_keys=[]`·`result_failed_ids=[]`, `requirements-trace.json` 요구 키 **237개**, 카운터 전부 0·`counter_provenance` 4분류·`audit_measured` |

### 2.6 시험 매트릭스 확인 포인트 (244/244)

- `test-results.json`(schema `reb.r8.test-results.1`): **총 244 / PASS 244 / FAIL 0**, `all_pass=true`, `preserved_221_ids_preserved=true`, `preserved_238_ids_preserved=true`, `registered_ids_match_plan=true`, 실행 시각 `2026-12-30T22:09:29~22:10:11+09:00`, `output_root_guard.required_arg=\"--output-root\"`·`guard_runs_before_first_write=true`.
- 레거시 66개 식별자 유지: `A-01~06` 6건 · `B-01~13` 13건 · `C-01~12` 12건 · `D-01~14` 14건 · `F-01~07` 7건 · `G-01~08` 8건 · `R-01~05` 5건 · `Z-01` 1건.
- R1 신규 36개: RE-01~06(6) · RB-01~06(6) · RC-01~06(6) · RF-01~08(8) · RI-01~10(10).
- R2 신규 28개: AP-01~08(8) · SG-01~08(8) · EV-01~08(8) · TR-01~04(4).
- R3 신규 34개: OUT-01~06(6) · PA-01~05(5) · TS-01~03(3) · GO-01~05(5) · FT-01~06(6) · REC-01~04(4) · DEP-01~03(3) · POST-01~02(2).
- R4 신규 26개: PA-06~10(5) · TS-04~06(3) · FT-07~12(6) · CF-01~04(4) · AR-01~03(3) · OUT-07~10(4) · POST-03(1).
- R5 신규 14개: OUT-11~15(5) · TS-07~10(4) · FT-13~15(3) · POST-04~05(2).
- R6 신규 17개: `R6-OWN-01~05`(5) · `R6-CLN-01~03`(3) · `R6-FA-01~05`(5) · `R6-REC-01~03`(3) · `R6-SEQ-01`(1).
- R7 신규 17개: `R7-OWN-01~04`(4) · `R7-CLN-01~06`(6) · `R7-FA-01~05`(5) · `R7-POST-01~02`(2).
- **R8 신규 6개**(기존 238 ID 전원 보존): `R8-FA-01~03`(3, `REB8-N01`) · `R8-REC-01`(1, `REB8-OBS-03`) · `R8-OWN-01`(1, `REB8-OBS-01`) · `R8-POST-01`(1, `REB8-OBS-02`).
- 기존 238개 ID 중 기대값·픽스처·설명을 갱신한 시험(보고): `OUT-09`(샌드박스 실행 rc 1, `final_exit_success=False`, 가드 경계·배타 생성 동일)·`OUT-15`(R7 기준선 보호·835엔트리·작업단위 `…-R8`)·`R7-OWN-03`(`TEST_FIXTURE_OUTSIDE_R8_TMP_ROOT`)·`R7-FA-05`(실제 `verify_integrity()` 비정상 검증 포함)·`R7-POST-01`(`FINAL_835_POST_VALIDATION`·`REB8-OBS-02` 마커)·설명·수치 갱신 `TR-04`·`OUT-01`·`POST-01`·`POST-05`. 구체 내역은 보고서 §2와 `requirements-trace.json`에 있습니다. 나머지 230개 기존 시험은 무수정으로 통과했다고 제출되었습니다.
- 시험 카운터: `real_approval_issued=0`, `real_product_execution_count=0`, `real_pre_a_measurement_count=0`, `l3_applied_count=0`, `original_chmod_count=0`, `network_calls=0`, `synthetic_only=true`, `synthetic_temp_root_cleanup_remaining=0`; 각 카운터 출처는 `counter_provenance`(4분류)와 `audit_measured`(`socket_connect_calls=0`, `chmod_calls=0`, `chmod_protected_calls=0`)에 기재.
- `trace-consistency-check.json`: `plan_equals_results=true`, `results_equals_trace=true`, `expected_total=244`, `results_total=244`, `legacy_66_ids_present=true`·`legacy_102_ids_present=true`·`preserved_130_ids_present=true`·`preserved_164_ids_present=true`·`preserved_190_ids_present=true`·`preserved_204_ids_present=true`·`preserved_221_ids_present=true`·`preserved_238_ids_present=true`, `r5_new_ids_present=true`·`r6_new_ids_present=true`·`r7_new_ids_present=true`·`r8_new_ids_present=true`, `required_requirement_keys_present=true`, `missing_requirement_keys=[]`, `result_failed_ids=[]`, `all_consistent=true`.
- `requirements-trace.json`: 요구 키 **237개** (`REB8-N01`·`REB8-OBS-01`·`REB8-OBS-02`·`REB8-OBS-03`·`R8-FA01`·`R8-FA02`·`R8-FA03`·`R8-REC01`·`R8-OWN01`·`R8-POST01`·`REB7-*`·`R7-*`·`R6-*`·`REB6-*`·`R5-*`·`REB5-*`·`R4-*`·`REB4-*`·`R3-*`·`REB3-*`·`REB2-*`·`R2-*` 등), 시험 244건 전원 매핑·`all_pass=true`.
- `test-log.txt`: 시험별 PASS/FAIL 로그(32,569B, 시작 헤더 1 + 시험 244, L239~L244가 R8 신규 6건).
- `r8_post_confirm_faults` 9종: `FINAL_ACCEPTANCE_POST_CONFIRM_RECORD_PRESENT_FALSE` · `…MISMATCH_REASONS_MALFORMED` · `…REASON_ABNORMAL` · `…STATE_NOT_COMPLETED` · `…RECORD_STRUCTURE_BAD` · `…SEPARATE_ROW_MISMATCH` · **`…SEPARATE_ROW_ABSENT`** · **`…SEPARATE_ROW_FORMAT`** · **`…DUMP_UNAVAILABLE`**.

### 2.7 경계·미확인·정직 표기 확인

- `approval_issued: false` / `REAL_EXECUTION_LAYER_READY=False` / `REAL_EXECUTION_LAYER=NOT_READY` / `PRE_A=NOT_RUN` / `EXECUTION=BLOCKED` — 어떤 R8 산출물도 실제 실행 승인이 아님을 확인해 주세요.
- 실제 제품 `663건` = **`NOT_RUN`(0회)**, `ELR1-F07-G1~G5`·`TR-GATE-01~05` = `UNCONFIRMED`(0/5) 상태가 유지되는지 확인해 주세요.
- 운영용 HK 승인 채널 진본성 검증 수단 미연결(`UnconnectedAuthenticityPlugin` 기본 fail-closed) — `ALLOW_REAL_DISPATCH` 생성 0건·`approval_issued=false`가 유지되는지 확인해 주세요.
- `d03_isolated: true`, `d03_mixed: false`, `/workspace/dart` 무변경, 실제 제품 실행 0, 외부 발송·AI 호출 0건, 추가 비용 `$0`.
- **투명 기재 ①(08:49 KST 사고 이력 유지 + R3/R4/R5/R6/R7/R8 신규 사고 0건)**: 2026-12-30 08:49 KST R2 초기 시험 실행기가 R1 폴더 4파일을 덮어쓴 사고를 삭제·축소하지 않고 `bridge_output_guard.R2_WRITE_INCIDENT_RECORD`·R8 보고서·이 요청서에 유지했습니다(`original_write_prohibition_complied=false`·`incident_disclosed=true`·`byte_restore_reported=true`). R1 복원 후 `SHA256SUMS` 27/27 OK, R2 `31/31 OK`, R3 `34/34 OK`, R4 `34/34 OK`, R5 `36/36 OK`, R6 `34/34 OK`, R7 `34/34 OK`, R1·R2·R3·R4·R5·R6·R7·기존 598 모두 전후 동일입니다. **R3·R4·R5·R6·R7·R8 작업 중 보호 대상 쓰기는 0건**(`changed/missing/added=0/0/0`)이며, 가드 시험은 임시 더미 디렉터리와 검사 전용 경로만 사용했습니다(subprocess rc 78 확인). REB8-N01·OBS-01·OBS-02·OBS-03은 정적 결함이었고 실제 신규 보호 파일 손실은 관측되지 않았습니다.
- **투명 기재 ②(R3 시작 시각 정오표)**: R3 보고서의 시험 시작 시각 13:01:15 KST는 오기이며, 원시 기록(`test-results.json` `started_at_kst` `2026-12-30T13:01:11+09:00`, `test-log.txt` 첫 줄 `13:01:11.408`) 기준 **13:01:11 KST**가 정확합니다(R3 종료 시각 13:02:09 양쪽 일치). R3 원본 파일은 수정하지 않았고 R4·R5·R6·R7·R8에서도 그대로 유지합니다. `bridge_output_guard.R3_START_TIME_ERRATA`·R4 보고서 §8에 정오표로 기록되어 있습니다.
- **투명 기재 ③(R4 N06 계측 필드 정오표)**: R4 `pre-fix-counterexamples-r4.json` 원본은 **수정하지 않았고**(sha256 `e219824b2123d5955f13a9c9031a3c7af455b840221483c1f42c7982aa41606d`, R4 `SHA256SUMS.txt` 핀 일치), R5의 신규 `r4-counterexample-field-errata.json`·`bridge_output_guard.R4_N06_COUNTEREXAMPLE_FIELD_ERRATA`·R5 보고서 §8 기록을 R8에서도 그대로 유지합니다. `POST-04` 시험이 R5 산출물 기준선으로 검증합니다.
- **투명 기재 ④(종료 코드 계약 0/2/78)**: rc 0=OK, rc 2=CLI_USAGE_ERROR(argparse 필수 인자 누락 — 검사·쓰기 전), rc 78=POLICY_DENIED(보호/비허용/위험 대상 — guard 거부)로 의미를 구분해 `EXIT_CODE_CONTRACT`로 문서화되어 있습니다(REB4-OBS-01 유지). 참고로 `post_validate_r8.py`는 `REB8-OBS-02`에 따라 내용 동일성·관측 순서·필수 선행 검증 자료가 모두 충족일 때만 rc 0을 반환하고, 그 외에는 rc 1로 종료합니다(실제 이번 실행은 `final_exit_success=true`·rc 0).
- **투명 기재 ⑤(835 관측 구간·최종 관측)**: `preservation-comparison.json`의 대조는 `22:07:24~22:10:23 KST`(179초) 시험 구간 전후 두 시점 관측이며, `post-validation.json`은 모든 R8 산출물 생성 후 별도 마지막 단계(`22:11:34.976~22:11:35.564 KST`)의 최종 835 사후 대조입니다. 둘 다 `proven_whole_period_no_change_warranty=false` — 전 작업 기간 연속 무변경 보증이 아닙니다. 835엔트리 / 40,035,901B는 중복 미제거 관리 집계(기존 800 = 598 + R1 28 + R2 32 + R3 35 + R4 35 + R5 37 + R6 35, + R7 35)이며 신규 동결 범위 승인이 아닙니다.
- **투명 기재 ⑥(기대값·설명 재검토)**: R8는 R8 의미 변경에 따라 `OUT-09`·`OUT-15`·`R7-OWN-03`·`R7-FA-05`·`R7-POST-01`의 기대값을 변경하고 `TR-04`·`OUT-01`·`POST-01`·`POST-05`의 설명·수치를 갱신했습니다. 같은 시험 ID를 유지했으며 시험 삭제·ID 제거는 없습니다. 보고서 §2와 `requirements-trace.json`에 명시했습니다.
- **투명 기재 ⑦(카운터 출처)**: 0 카운터는 일괄 선언값이 아니라 4분류(`MEASURED`/`CODE_PATH_BLOCKED`/`DECLARED`/`UNOBSERVED`)로 출처를 표기했습니다.
- **투명 기재 ⑧(R7 정책 유지)**: R7의 불확실 잔존 자동 삭제 포기·보존·보고 fail-safe(`prefer_preserve_and_report_over_unproven_automatic_deletion=true`, `delete_mechanism=NONE — NO_RENAME_NO_UNLINK_NO_CHMOD`, `quarantine_restore_performed=false`)와 활성 작업 단위 앵커(`WORK_UNIT_ANCHOR_POLICY`, 프로세스-로컬)를 R8에서 변경 없이 유지했습니다. R8은 이 정책의 동작을 바꾸지 않았습니다.
- **투명 기재 ⑨(평가기 단독 범위 잔존)**: `evaluate_final_acceptance_state(..., require_separate_record=False)`는 순수 평가 범위로 남아 있으며 별도 행 없는 상태에서 `verified=True`를 반환할 수 있습니다. 이는 감사 수용 판정이 아니며 수용 소비자(`recover`·`verify_integrity`·파이프라인 사후 재조회)는 모두 `evaluate_final_acceptance_for_acceptance`(`require_separate_record=True`)를 사용합니다.

## 3. 제출 사실 요약 (검증 대상 진술)

아래 수치는 이번 R8 제출물이 주장하는 값이며, 독립 검토 대상입니다.

- **교정 범위**: `REB8-N01`(R8-A — 별도 확정 행 필수성·회복·무결성 평가 통일) / `REB8-OBS-01`·`REB8-OBS-02`·`REB8-OBS-03`(R8-B — FD 인코딩 예외·관측 종료 코드 논리곱·비객체 회복 구조화 응답, `R7-FA-05` 실제 무결성 검증 강화) / R8-C 회귀·보존·합성 trial.
- **교정 전 반례 재현**: **4/4 재현** (`pre-fix-counterexamples-r8.json`, 6,953B; R7 35파일 `SHA256SUMS.txt` 34/34 일치·무변경·aggregate `5f84f596b096a3efbf7ecdc184e4f4119fbeb2570bf4a64b63967f1f510508cd`, R6 34/34, R5 36/36, R4 34/34, R3 34/34, R2 31/31, R1 27/27 일치, `r7_originals_untouched=true`, `prefix_temp_root_residue=0`).
- **교정 후 전체 시험**: **244/244 PASS · 0 FAIL** (`test-results.json`, 273,259B; `test-log.txt`, 32,569B), 기존 238 ID 전원 보존 + R8 신규 6, 시험 카운터 전부 0(출처 4분류), `synthetic_only=true`, `r8_post_confirm_faults_total=9`.
- **요구 추적**: `requirements-trace.json`(51,809B) 요구 키 237개, 시험 244건 전원 `all_pass=true`; `trace-consistency-check.json`(756B) `all_consistent=true`(계획 244 = 결과 244 = 추적 244, 레거시 102·보존 130·164·190·204·221·238 ID 전원, `REB8-*`·`R8-*` 요구 키 전원).
- **합성 통합 파이프라인 1회 시험**: `synthetic-pipeline-trial.json`(47,439B) — `mode=SYNTHETIC_TEST`, `synthetic_only=true`, `real_execution=false`, `approval_issued=false`, `execution_id=EXEC-SYNTH-TRIAL-R7`, `decision=SYNTHETIC_VALIDATION_PASS`, `completed=true`, `final_state=COMPLETED`, `ledger_states=[REQUESTED, VALIDATED, AUTHORIZED, DISPATCH_MARKED, RUNNING, RESULT_CAPTURED, VERIFIED, COMPLETED]`, `pre_completion_verification.confirmed=true`, `final_acceptance_confirmed=true`, `final_acceptance_confirmation_recorded=true`, `final_acceptance_transaction_committed=true`, `final_acceptance_post_commit_reread_verified=true`, `final_acceptance_content_verified=true`, `final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_post_read_evaluation.verified=true`·`separate_record_required=true`·`separate_record_present=true`·`separate_lookup_state=SEPARATE_ROW_PRESENT`·`separate_record_consistent=true`, `final_acceptance_post_state.checks` 4/4, `ledger_events` 11개(마지막 `FINAL_ACCEPTANCE_CONFIRMED`, seq 11), `final_acceptance_record`(증거 sha256 `9522a30093830d9afc04767eeb2ffe4203db54b112635334c5a27897678f8a33`, 결과 sha256 `7b9fdd63198926071ada5261c39c8da32a70d366f785e857e615d14f27b9593b`, 봉인 영수증 sha256 `d53c6e461f8c9822d505950c2d171a3f6c791b38ce8d5a3398f90c7050e9de39`, 명령 핀 sha256 `54be792a69276cc7b22c456da9d61a24b7dabd0bf0a21545dfcb95f1cac80617`, 승인 sha256 `1fba44e7f932bedbeafa62d99b8e0a050b55aa51f3e19f52919d09a6a91bc999`, `confirmation_event_seq=11`, `confirmed_at_utc=2026-12-30T13:10:28.364385Z`), 증거 `final_trust_verdict=PASS`, `generated_equals_disk_bytes=true`, `disk_evidence_revalidated=true`, 독립 비교, 샌드박스 종료 후 삭제.
- **보존 검증(835엔트리)**: `preservation-comparison.json`(12,610B) — 기존 598(27,956,627B) + R1 28(1,098,989B) + R2 32(1,403,369B) + R3 35(1,616,811B) + R4 35(1,782,078B) + R5 37(1,908,761B) + R6 35(2,059,765B) + R7 35(2,209,501B) = **관리상 합계 835엔트리 / 40,035,901B**(중복 미제거), `total_changed=0`·`total_missing=0`·`total_added=0`·`all_identical=true`; `observation_window` 22:07:24~22:10:23 KST(179초), `claim_scope.proven_whole_period_no_change_warranty=false`; `post-validation.json`(18,888B, `FINAL_835_POST_VALIDATION`) 별도 마지막 단계 최종 835 사후 대조 `835/835`, `0/0/0`, `all_identical=true`(관측 22:11:34.976~22:11:35.564 KST, `observation_started_after_last_other_artifact=true`, `last_other_artifact=final-validation.json` mtime 22:11:30.746 KST, `required_prior_validation_materials_ok=true`, `final_exit_success=true`, `exit_code=0`); 원본 bridge-01 `SHA256SUMS.txt` 20/20 OK·파일 수 21 유지, R1 `27/27`·28, R2 `31/31`·32, R3 `34/34`·35, R4 `34/34`·35, R5 `36/36`·37, R6 `34/34`·35, R7 `34/34`·35 유지.
- **출력 루트 강제 가드**: `bridge_output_guard.py`(61,771B) — `--output-root` 필수, 허용 루트 2곳(`/workspace/downloads/iaas-real-execution-bridge-01-r8`, `/workspace/.tmp/iaas_bridge_01_r8`) 외 rc 78 hard-fail, `guarded_create_text()` O_EXCL·`verify_open_file_object()`(dev/ino·`/proc/self/fd`), `guarded_replace_text()` `text.encode` 선행(L973) 후 `os.open`(L976)·단일 `try/finally`, `WorkUnitAnchor`·`_ACTIVE_WORK_UNIT_ANCHOR`·`evaluate_work_unit_claim()`·`WORK_UNIT_ANCHOR_POLICY`, `FILE_OBJECT_CLEANUP_POLICY` 대안 A·`_cleanup_created_file()` 무삭제 관찰·`classify_cleanup_status()`, `EXIT_CODE_CONTRACT`(0/2/78), `R2_WRITE_INCIDENT_RECORD`·`R3_START_TIME_ERRATA`·`R4_N06_COUNTEREXAMPLE_FIELD_ERRATA` 보존.
- **실행 의존성 매니페스트**: `execution-input-manifest.json`(27,190B) — schema `reb.r8.execution-input-manifest.1`, `cb_final_pin_sets` 3집합(`new_frozen_scope_approved=false`), R8 AST import closure 9 + 명시 비-AST 3 = 관리 **12파일 / 525,831B**, `r3_dependency_relationship`(`r8_ast_import_closure_count=9`·`r8_managed_total=12`·`r7_managed_total=12`), `r8_correction_tool_set`(검증·교정 도구 8파일, `TOOL_NOT_EXECUTION_INPUT` — 실행 의존 집합 아님), legacy 4집합 참조, 원위치 측정 대상 VERIFICATION_SET 64 / PRE-A 387(21,272,165B) / CB-FINAL `CB_FINAL_TRUST_BASELINE_5`·`CB_FINAL_RUNTIME_MEASURE_5`.
- **최종 검증**: `final-validation.json`(19,317B) — `all_valid=true`, `issues=[]`, 전 파일 UTF-8 텍스트(32파일 2,291,671B — 최종 검증·체크섬 생성 전 기준), 임시 잔존 0, 시험 244/244, 원본 20/20, R1 27/27, R2 31/31, R3 34/34, R4 34/34, R5 36/36, R6 34/34, R7 34/34, 보존 835 동일, `final_post_validation_step.pending_after_this_file=true`(OBS-01 순서).
- **원본 체크섬**: `bridge-01-r8/SHA256SUMS.txt` 34항목 `sha256sum -c` **34/34 OK**, 자기 제외 비순환.
- **경계**: `d03_isolated=true`, `d03_mixed=false`, `/workspace/dart` HEAD 무변경, 실제 제품 663건 0회, 외부 발송·AI 호출 0건, 추가 비용 `$0`.

## 4. 제한·경계

- **승인 발급·승인 주장 금지**: `approval_issued`는 항상 `false`입니다. `00-CASE-MANIFEST.json`의 `approval_issued`도 `false`이며, 이 폴더의 어떤 파일도 실제 실행 승인이 아닙니다.
- **실제 제품 663건(및 일부) 실행 0회**: R8의 모든 시험은 **합성 검증 + 정적 검증**이며 실제 제품 경로·실 사용자 데이터·실 도메인에 접촉하지 않았습니다.
- **실제 실행 경로 영구 차단**: `run_real_execution_request()`는 `REAL_EXECUTION_LAYER_READY=False` 모듈 상수로 `REAL_EXECUTION_LAYER_NOT_READY` 차단합니다. 운영용 HK 승인 채널 진본성 검증 수단은 아직 HK가 지정·연결하지 않았습니다.
- **실제 경로 승인 미완(`PENDING_HK`)**: EXEC-PRE-R1 제안 경로와 브릿지 승인 슬롯 루트는 승인 전이며 아무것도 생성되지 않았습니다.
- **실제 후보 4종의 `BOUNDED_FILE_WRITE` 상한**: HK가 승인 리소스 한도에서 확정해야 하며 현재는 합성 시험 값(64KiB)만 사용했습니다.
- **교정 전 반례 4건과 244개 시험은 제출자(합성·정적) 실행 기록**이며 Astra 독립 재실행 결과가 아닙니다.
- **보존 검증 범위**: 관측 시점(22:07:24~22:10:23 KST 시험 구간 및 22:11:34.976~22:11:35.564 KST 별도 마지막 관측) 파일별 SHA-256 동일성과 기존 기록 핀 일치이며, 전 작업 기간 연속 무변경 보증은 아닙니다. 835엔트리 / 40,035,901B는 중복 미제거 관리 집계입니다.
- **08:49 KST 사고 기록 보존**: R1 폴더 4파일 덮어쓰기 이력과 즉시 바이트 복원(R1 `SHA256SUMS` 27/27 OK)을 `R2_WRITE_INCIDENT_RECORD`·보고서·매니페스트·이 요청서에 그대로 유지했습니다. R3·R4·R5·R6·R7·R8 신규 사고 0건입니다.
- **R3 시작 시각 정오표**: R3 원본은 수정하지 않았고, R3 보고서 13:01:15 KST는 오기이며 원시 기록 기준 13:01:11 KST가 정확합니다(R4 보고서 §8·`R3_START_TIME_ERRATA`·R5·R6·R7·R8에서 유지).
- **R4 N06 계측 필드 정오표**: R4 원본은 수정하지 않았고, R5 신규 기록 `r4-counterexample-field-errata.json`·상수·보고서 §8을 R8에서도 유지합니다.
- **원본 bridge-01 21파일 참조**: 원본 `IAAS-REAL-EXECUTION-BRIDGE-01` 21파일은 공개 게시되어 있지 않습니다. R7 기준선 35파일은 `iaas-bridge-01-r7-pilot-017/`(커밋 `9860f0dbe41194bc2f763f32340b2b53d5f85329`)에, R6 기준선 35파일은 `iaas-bridge-01-r6-pilot-016/`(커밋 `1ab1a83d3ce99cc60be1da25980cbe36a8fd94a1`)에, R5 기준선 37파일은 `iaas-bridge-01-r5-pilot-015/`(커밋 `b7bcbc0f35e047aa045d16ffeb8e8bb48d13fdfb`)에, R4 기준선 35파일은 `iaas-bridge-01-r4-pilot-014/`(커밋 `a5ca83bafc0114a5dc1514fa08c642cdf176cada`)에, R3 기준선 35파일은 `iaas-bridge-01-r3-pilot-013/`(커밋 `168c6ab607967c41d6028732e1d30f0ca11fcf72`)에, R2 기준선 32파일은 `iaas-bridge-01-r2-pilot-012/`(커밋 `344143b46c63f3def206c5ed190008d0cd5a9b26`)에, R1 기준선 28파일은 `iaas-bridge-01-r1-pilot-011/`(커밋 `16bcc23daa001e413aee335889c8159c67b05054`)에 공개되어 있습니다. 원본이 필요하면 `additional_material_requests`로 요청해 주세요.
- **GitHub 본문 접근 차단 시**: 이 문서·보고서 본문을 raw URL로 읽지 못하면 HK가 게시본 38파일 전체를 담은 **단일 원문 번들**(`all38.zip`, 게시 파일과 바이트 동일)로 병행 전달합니다.
- 회신은 hk가 Pickle 채팅에 원문 그대로 붙여넣어 전달합니다. 본문 보고서 + 맨 끝 JSON 블록을 한 덩어리로 그대로 주세요.
- 이 게시물은 **IAAS 전용**입니다(`d03_isolated: true`, `d03_mixed: false`, `D-03` 폴더·파일 무접촉).

---

## 5. 상세 보고서 본문 원문 (`bridge-01-r8/00-BRIDGE-01-R8-REPORT.md` 바이트 그대로)

# IAAS-REAL-EXECUTION-BRIDGE-01-R8 — 최종 제한 교정·통합시험 보고서

- 대상: Astra Round 8 독립 기술 재검토(`IAAS-BRIDGE-01-R7-PILOT-017-R8`, Handover v14.8, 판정 `FAIL — LIMITED FINAL CORRECTION REQUIRED`)의 유일한 차단 지적 **`REB8-N01`(Medium)** + 비차단 관측 3건(**`REB8-OBS-01` · `REB8-OBS-02` · `REB8-OBS-03`**, Low)
- 작업 단위: `IAAS-REAL-EXECUTION-BRIDGE-01-R8` (Astra §15 권고 작업 단위)
- 산출물 경로: `/workspace/downloads/iaas-real-execution-bridge-01-r8/` (**35파일**, `SHA256SUMS.txt` 34/34 OK)
- 보호 기준선: **835엔트리 / 40,035,901 B** (기존 800 + R7 35) 변경·누락·추가 **0/0/0** — 시험 구간 대조 + 최종 `FINAL_835_POST_VALIDATION` 관측 양쪽
- 합성 회귀: **244/244 PASS / 0 FAIL** (기존 238개 ID 전원 보존 + R8 신규 6건)
- 교정 전 반례: **4/4 재현** (`REB8-N01` · `REB8-OBS-01` · `REB8-OBS-02` · `REB8-OBS-03`)
- 경계 유지: `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=False`, `PRE_A=NOT_RUN`, `EXECUTION=BLOCKED`, 실제 제품 `663건 NOT_RUN`, `D-03` 완전 분리, `/workspace/dart` 무변경, GitHub push 없음(Pilot-018 별도)

---

## 1. 지적별 교정 내역

### REB8-N01 (Medium — 유일한 차단) — 별도 확정 행 필수성·회복·무결성·사후 재조회 평가 통일

**원본 결함(R7)**: 공통 평가기 `evaluate_final_acceptance_state()`가 `separate_record is None`일 때 별도 확정 행 비교를 **건너뛰었다**. 정상 형식의 확정 상태와 별도 조회 기록 부재가 동시에 발생하면 `recover()`가 `completion_accepted=True`·`ALREADY_COMPLETED_REFUSE_RERUN`으로 최종 수용을 허용했고, 파이프라인 사후 평가기와 무결성 평가기도 별도 행 없이 `verified=True`를 반환할 수 있었다. (교정 전 반례 `REB8-N01`에서 R7 원본으로 실제 재현·기록)

**교정 (`bridge_ledger.py` · `bridge_pipeline.py`)**:
- **평가 범위 분리(단독 평가 vs 확정 수용)**: `evaluate_final_acceptance_state(..., require_separate_record=False, separate_lookup_state=None)` — 기본값은 순수 평가기 단독 사용 범위이고, `FINAL_ACCEPTANCE_EVALUATOR_SCOPES`에 두 범위를 기계 판독 가능하게 선언했다.
  - **확정 수용용 계약** `evaluate_final_acceptance_for_acceptance()` (`require_separate_record=True`)를 신설하고, 실제 수용 소비자 **`recover()` · `verify_integrity()` · 파이프라인 사후 재조회(`evaluate_final_acceptance_post_state`)**가 전부 이 계약을 사용한다.
  - 별도 조회 결과가 `None`(행 부재·조회 전체 부재)이면 검사 생략이 아니라 **명시적 실패 `SEPARATE_RECORD_REQUIRED_MISSING`**이다.
  - 별도 값이 객체가 아니면 **형식 오류 `SEPARATE_RECORD_NOT_OBJECT`**로 내용 불일치와 구분한다.
  - 별도 객체가 있으면 **전 필드 일치**(`FINAL_ACCEPTANCE_RECORD_FIELDS` ∪ 양쪽의 모든 키)를 강제하고 하나라도 다르면 **`SEPARATE_RECORD_CONTENT_MISMATCH:<필드>`**로 거절한다. `separate_record_consistent=True` + 명시적 존재가 `verified=True`의 필수 조건이다.
  - 조회 상태(`SEPARATE_ROW_PRESENT` / `SEPARATE_ROW_ABSENT` / `SEPARATE_LOOKUP_UNAVAILABLE` / `SEPARATE_LOOKUP_NOT_OBJECT` / `SEPARATE_ROW_FORMAT_ERROR`)를 결과에 그대로 기록한다.
- **`recover()`**: `_classify_separate_lookup()`으로 별도 조회(`get()`)를 분류하고(조회 예외도 구조화된 결측 증거로 처리), 수용 계약 평가가 실패하면 기존 커밋 기록은 보존하되 현재 수용을 거절한다. `record_present=True` + 정상 주 사유인데 수용 계약만 실패한 경우 별도 분기로 `reason_code` ∈ {`SEPARATE_RECORD_REQUIRED_MISSING` / `SEPARATE_RECORD_FORMAT_ERROR` / `SEPARATE_RECORD_CONTENT_MISMATCH`}, `reason_class` ∈ {`SEPARATE_RECORD_EVIDENCE_MISSING` / `SEPARATE_RECORD_FORMAT_ERROR` / `RECORD_CONTENT_MISMATCH`}, `operator_followup=INDEPENDENT_SEPARATE_RECORD_LOOKUP_REQUIRED` 등을 반환하며, `auto_resume_allowed=False` · `auto_rerun_allowed=False` · `approval_reuse_allowed=False` · `independent_reverification_required=True`를 유지한다.
- **`verify_integrity()`**: `_read_separate_final_acceptance_row()`로 **독립적인 별도 재조회**를 수행하고 동일한 수용 계약으로 평가한다. 별도 행이 없으면 `FINAL_ACCEPTANCE_RECORD_BINDING_MISMATCH:<id>`와 함께 **`SEPARATE_RECORD_REQUIRED_MISSING:<id>`** 이슈를, 형식 오류면 `SEPARATE_RECORD_FORMAT_ERROR:<id>`를 남긴다.
- **파이프라인 사후 재조회**: `evaluate_final_acceptance_post_state()`가 수용 계약으로 위임한다. 사후 덤프에서 별도 행이 없거나(`SEPARATE_ROW_ABSENT`), 형식 오류거나(`SEPARATE_ROW_FORMAT_ERROR`), 덤프 자체가 없으면(`SEPARATE_LOOKUP_UNAVAILABLE`) `final_acceptance_confirmed=False` · `POST_COMMIT_REREAD_MISMATCH`(또는 덤프 부재 시 `post_commit_dump_unavailable=True`)로 거절하고, 커밋 기록(`final_acceptance_transaction_committed=True`)은 보존한다.
- 시험 전용 fault 3종 추가: `FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_SEPARATE_ROW_ABSENT` · `…_SEPARATE_ROW_FORMAT` · `…_DUMP_UNAVAILABLE` (`R8_POST_CONFIRM_FAULTS` 9종).

**Astra 종결 조건 8항 대응**

| 조건 | 구현 결과 | 증거 시험 |
|---|---|---|
| 정상 상태 + 동일한 별도 행 | 수용 가능(`verified=True`, `separate_record_consistent=True`) | `R8-FA-01`(e) · 정상 trial · `FT-11` |
| 정상 상태 + 별도 조회 전체 부재 | 수용 거절(`SEPARATE_RECORD_REQUIRED_MISSING`) | `R8-FA-01` · `R8-FA-02` |
| 정상 상태 + 별도 확정 행 부재 | 수용 거절(`SEPARATE_RECORD_REQUIRED_MISSING`) | `R8-FA-01` · `R8-FA-02` · `R8-FA-03` |
| 정상 상태 + 별도 행 형식 오류 | 수용 거절(`SEPARATE_RECORD_NOT_OBJECT`) | `R8-FA-02` · `R8-FA-03` |
| 정상 상태 + 별도 행 내용 불일치 | 수용 거절(`SEPARATE_RECORD_CONTENT_MISMATCH`) | `R8-FA-02` · `R7-FA-04` |
| 비정상 주 상태 + 정상 별도 행 | 수용 거절 | `R7-FA-01`~`R7-FA-04` |
| 근거 불충분 상태의 회복 | 독립 확인 요구(`independent_reverification_required=True`) | `R8-FA-01` · `R8-FA-03` · `FT-07`~`FT-10` |
| 모든 미확정 분기 | 자동 재실행·승인 재사용 금지(`auto_rerun_allowed=False`, `approval_reuse_allowed=False`) | `R8-FA-01` · `R8-FA-02` · `R8-FA-03` · `R7-FA-05` |

### REB8-OBS-01 (Low) — 교체 FD 개방 이전 인코딩 완료로 인코딩 예외 시 FD 누수 0

**원본 결함(R7)**: `guarded_replace_text()`가 교체 대상 파일 FD를 먼저 `os.open` 한 뒤 `data = text.encode(encoding)`을 FD 종료 `try/finally` 진입 이전에 수행 → 지원하지 않는 인코딩/변환 불가 문자열 예외 시 FD가 닫히지 않았다(교정 전 반례에서 `UnicodeEncodeError`·`LookupError` 각각 FD 1개 누수 재현).

**교정 (`bridge_output_guard.py`)**: `data = text.encode(encoding)`을 **`os.open` 이전**으로 이동해 인코딩 실패 시 FD 자체가 열리지 않는다(내용·inode 무변경). FD가 열린 직후부터는 신원 검증·쓰기·`fsync`·예외 전 경로가 하나의 `try/finally` 안에 있어 모든 종료 경로에서 FD가 닫힌다. 시험 `R8-OWN-01`이 세 가지 인코딩 실패(ASCII 변환 불가 2종·미지 코덱 1종)에서 **FD 누수 0**, 내용·inode 불변, 실패 후 정상 교체 가능, 그리고 정적 순서(`text.encode` 위치 < `os.open` 위치)를 확인한다.

### REB8-OBS-02 (Low) — 최종 종료 성공 조건에 관측 순서·필수 선행 검증 자료 성공 결합

**원본 결함(R7)**: `post_validate_r7.py`의 종료 코드는 `return 0 if out["all_identical"] else 1`로 내용 동일성만 보았다. 관측 순서 위반과 `final-validation.json` 부재/불통과는 기록만 되고 종료 코드에 반영되지 않았다(교정 전 반례에서 두 조건 모두 위반인데 rc 0 반환 재현).

**교정 (`post_validate_r8.py`)**: `_final_exit_decision(all_identical, observation_started_after_last_other_artifact, required_materials_ok)`로 **세 조건의 논리곱**을 종료 성공으로 정의하고 `return 0 if final_exit_success else 1`로 종료한다. `_required_prior_materials_status()`가 필수 선행 검증 자료 9종(`final-validation.json` — 존재 + `all_valid=true` + `issues=[]`, `test-results.json`, `requirements-trace.json`, `trace-consistency-check.json`, `pre-fix-counterexamples-r8.json`, `synthetic-pipeline-trial.json`, `execution-input-manifest.json`, `preservation-comparison.json`, `00-BRIDGE-01-R8-REPORT.md`)의 존재·성공을 판정한다. 내용 동일성(`content_identity_result`)과 관측 절차 정상성(`observation_procedure_result`)은 별도 결과로 기록하되 최종 성공은 양쪽(그리고 선행 자료) 모두 충족일 때만이다. 시험 `R8-POST-01`이 8조합 진리표·가짜 선행 자료 디렉터리 3형태(부재/`all_valid=false`/전건 성공)·정적 종료문을 검증한다.

### REB8-OBS-03 (Low) — 비객체 회복 반환의 구조화된 미확정 응답 + FA-05 검사 범위 일치화

**원본 결함(R7)**: `recover()`가 평가 실패 후 `fas.get("record_present")`를 비객체 `fas`(None/list/str/int)에 직접 호출해 `AttributeError`로 중단됐다(교정 전 반례에서 재현). 또한 `R7-FA-05` 시험은 주석에서 "ledger confirm integrity rejects …"를 언급했지만 `verify_integrity()`를 실제로 호출하지 않았다(보증 범위 과대).

**교정 (`bridge_ledger.py` · `run_bridge_r8_tests.py`)**:
- `recover()`는 `isinstance(fas, dict)` 확인 후 아니면 `.get()` 없이 구조화된 미확정 응답을 반환한다: `action=COMPLETED_FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION`, `final_acceptance_state_not_object=True`, `final_acceptance_state_type=<타입명>`, `final_acceptance_evaluation_failures=["EVALUATION_INPUT_NOT_OBJECT", …]`, `reason_code=reason_class=FINAL_ACCEPTANCE_STATE_FORMAT_ERROR`, 수용 거절·재실행/재사용 금지·독립 재검증 요구. 별도 조회(`get()`) 예외도 구조화된 결측 증거(`SEPARATE_LOOKUP_UNAVAILABLE` + `final_acceptance_separate_lookup_error`)로 반환한다. 시험 `R8-REC-01`이 None/list/str/int 4형태와 조회 예외를 검증한다.
- `R7-FA-05`(ID 보존)의 주석·설명을 실제 검사 범위에 맞추고 **`verify_integrity()`를 실제로 호출**하도록 강화했다: 정상 원장 `ok=True` → 실행 행 결합 변조(`executions.evidence_sha256`) 후 `ok=False`(`FINAL_ACCEPTANCE_RECORD_BINDING_MISMATCH`) → 복원 후 `ok=True`. 아울러 단독 평가기 범위(`verified=True`, 비수용 판정)와 등가 별도 행이 있는 수용 계약(`verified=True`)을 분리해 확인한다.

---

## 2. 기존 238개 시험 ID 보존 및 기대값 명시 갱신 내역

기존 ID는 하나도 폐기하지 않았고, R8 의미 변경에 따라 아래 시험의 **기대값·설명만 투명하게 갱신**했다(동일 ID 유지, 사유 명시):

| ID | R7 기대값 | R8 기대값 |
|---|---|---|
| `OUT-09` | 샌드박스 실행 `new_target_rc == 0` | 가드 경계·배타 생성은 동일하나, 테스트 시점 산출물 디렉터리에 `final-validation.json`이 없어 **REB8-OBS-02 결합 조건상 rc 1**(`final_exit_success=False`, `required_prior_validation_materials_ok=False`)을 확인·기록 |
| `OUT-15` | R4~R6 기준선 보호(800엔트리, 사고 0) | R4~**R7** 기준선 보호(R7 SHA256SUMS 34/34·35파일, 835엔트리, R7/R8 사고 기록 0, 작업단위 `…-R8`, 이전 작업단위에 R7 포함) |
| `R7-OWN-03` | fixture 경계 코드 `TEST_FIXTURE_OUTSIDE_R7_TMP_ROOT` | R8 임시 루트 경계 코드 `TEST_FIXTURE_OUTSIDE_R8_TMP_ROOT` |
| `R7-FA-05` | 주석에 무결성 언급(실제 호출 없음) | **실제 `verify_integrity()` 비정상 검증 포함**(변조→거절→복원) + 단독/수용 범위 분리 명시 |
| `R7-POST-01` | `FINAL_800_POST_VALIDATION` 마커 | `FINAL_835_POST_VALIDATION` + `REB8-OBS-02`·`final_exit_success` 마커 |
| `TR-04` · `OUT-01` · `POST-01` · `POST-05` 설명 | R7 / 800 | R8 / **835** / 244 기준, 이전 238 ID 보존 |
| `POST-01` 요구 키 | `R3-POST01` 등 | `REB8-OBS-02` 추가, `STAGE_SEPARATION.final_835_post_validation` |

그 외 230개 기존 시험은 무수정으로 통과했다(`RQ-`, `RB-`, `RC-`, `RF-`, `RI-`, `AP-`, `SG-`, `EV-`, `TR-`, `OUT-`, `PA-`, `TS-`, `GO-`, `FT-`, `REC-`, `DEP-`, `POST-`, `CF-`, `AR-`, `R6-*`, `R7-*` 나머지 전부).

## 3. 신규 R8 표적 시험 6건 (전건 PASS)

| ID | 연결 지적 | 검증 내용 |
|---|---|---|
| `R8-FA-01` | REB8-N01 | 정상 주 확정 상태 + 별도 레코드 부재 조합 거절: 단독 평가기 범위 불변(`verified=True`), 수용 계약 `SEPARATE_RECORD_REQUIRED_MISSING`, 파이프라인 fault(`SEPARATE_ROW_ABSENT`)→`POST_COMMIT_REREAD_MISMATCH`, `recover()` 거절·독립 재확인 요구·재실행/재사용 금지, 등가 별도 행은 수용(음성 대조) |
| `R8-FA-02` | REB8-N01 | 별도 조회 전체 부재·형식 오류(문자열/리스트)·내용 오류(1필드 상이·여분 필드·누락 필드)를 평가기·파이프라인 fault 3종·`recover()` 각각에서 거절하고 형식 오류와 내용 불일치를 구분 |
| `R8-FA-03` | REB8-N01 | `recover()`와 `verify_integrity()`가 동일한 별도 행 필수 계약 적용: 실제 원장에서 별도 행 재조회 부재/형식 오류 시 각각 `SEPARATE_RECORD_REQUIRED_MISSING:` / `SEPARATE_RECORD_FORMAT_ERROR:` 이슈, 정상 복원 `ok=True`, 실행 행 변조 시 `FINAL_ACCEPTANCE_RECORD_BINDING_MISMATCH` |
| `R8-REC-01` | REB8-OBS-03 | 비객체 `final_acceptance_state` 반환(None/list/str/int)에서 예외 없이 구조화된 미확정 응답(`EVALUATION_INPUT_NOT_OBJECT`, `FINAL_ACCEPTANCE_STATE_FORMAT_ERROR`), 별도 조회 예외→`SEPARATE_LOOKUP_UNAVAILABLE` 구조화 |
| `R8-OWN-01` | REB8-OBS-01 | 인코딩 실패 3종에서 FD 누수 0·내용·inode 불변·이후 교체 가능 + 정적 `text.encode` < `os.open` 순서 확인 |
| `R8-POST-01` | REB8-OBS-02 | `_final_exit_decision` 8조합 진리표(AND), 필수 선행 검증 자료 상태 판정(빈 디렉터리·`all_valid=false`·전건 성공·`final-validation.json` 부재), 정적 종료문(`return 0 if final_exit_success else 1`, all_identical 단독 반환 부재) |

## 4. 교정 전 반례 재현 (`pre-fix-counterexamples-r8.json`) — 4/4

R7 기준선 35파일 / 2,209,501 B, `SHA256SUMS` 34/34 OK(체크섬 파일 sha `8aed28a8…fb18df`), aggregate `5f84f596b096a3efbf7ecdc184e4f4119fbeb2570bf4a64b63967f1f510508cd` 일치. R7 원본 무수정(읽기 전용 import·열람만, `sys.dont_write_bytecode`). R6/R5/R4/R3/R2/R1 핀 모두 일치.

| ID | R7 재현 관측 |
|---|---|
| `REB8-N01` (Medium) | R7 평가기 `separate_record=None` → `verified=True`(일치 None), 파이프라인 사후 평가기 별도 행 없이 `verified=True`, `recover()`가 `final_acceptance=None` 덤프에서도 `ALREADY_COMPLETED_REFUSE_RERUN`·`completion_accepted=True`·`final_acceptance_confirmed=True` 반환 |
| `REB8-OBS-01` (Low) | R7 `guarded_replace_text`에서 ASCII 변환 불가 문자열 → `UnicodeEncodeError`, FD 4→5(1개 누수); 미지 코덱 → `LookupError`, FD 5→6(1개 누수); 내용·inode 불변 |
| `REB8-OBS-02` (Low) | R7 `post_validate_r7.py`를 관측 순서 위반(미래 mtime 산출물)·`final-validation.json` 부재 상태에서 실행 → `all_identical=True`, `observation_started_after_last_other_artifact=False`, `final_validation_summary.present=False`인데도 **rc 0** |
| `REB8-OBS-03` (Low) | R7 `recover()`에 비객체 `fas`(None/list) → `AttributeError: 'NoneType'/'list' object has no attribute 'get'`; R7 `t_R7_FA05` 주석에 integrity 언급 있으나 `verify_integrity` 호출 없음 |

## 5. 합성 회귀 244/244

- `test-results.json`: `total=244`, `passed=244`, `failed=0`, `all_pass=true`, `preserved_221_ids_preserved=true`, **`preserved_238_ids_preserved=true`**, `r8_new_tests_total=6`, `r7_new_tests_total=17`, `r8_post_confirm_faults_total=9`, 시험 구간 `2026-12-30T22:09:29~22:10:11 KST`.
- `trace-consistency-check.json`: `all_consistent=true`, `preserved_238_ids_present=true`, `r8_new_ids_present=true`, `required_requirement_keys_present=true`, `result_failed_ids=[]`, `expected_total=244`.
- 카운터 출처 4분류 유지: `original_chmod_count=0`, `network_calls=0`, `synthetic_temp_root_cleanup_remaining=0`, 실승인·실실행·PRE-A 실측·L3 = `CODE_PATH_BLOCKED`.

## 6. 보존 대조 (835엔트리 / 40,035,901 B, 0/0/0) 및 REB7-OBS-01 + REB8-OBS-02 최종 관측

- **시험 구간 대조** `preservation-comparison.json`: before `22:07:24` → after `22:10:24 KST`(179초), **835엔트리**, changed/missing/added `0/0/0`, 기존 598/R1 28/R2 32/R3 35/R4 35/R5 37/R6 35/**R7 35** 각각 동일, 765/728/693/800 합계 동일.
- **최종 관측** `post-validation.json`(`FINAL_835_POST_VALIDATION`, REB7-OBS-01 + REB8-OBS-02): 모든 R8 산출물(trial·pre-fix 반례·시험 결과·의존성 매니페스트·보고서·`final-validation.json`) 생성 완료 **이후 마지막 단계**에서 835엔트리 전수 재해시 → `all_identical=true`, `total_changed/missing/added=0/0/0`, `after_total_835={835, 40,035,901}`, `observation_started_after_last_other_artifact=true`. **REB8-OBS-02 결합 조건**: `content_identity_result.all_identical=true` ∧ `observation_procedure_result.observation_started_after_last_other_artifact=true` ∧ `required_prior_validation_materials_result.ok=true`(`final-validation.json all_valid=true`, 필수 선행 자료 9종 성공) → `final_exit_success=true`, 종료 코드 0. 관측 후 생성 파일은 `SHA256SUMS.txt`(체크섬 매니페스트)뿐임을 기록.
- `final-validation.json`: `all_valid=true`, `issues=[]`, `r7_baseline` 34/34·35파일(aggregate `5f84f596…0508cd`), `r6_baseline` 34/34, `r5` 36/36·37, `r4` 34/34·35, `r3` 34/34·35, `r2` 31/31·32, `r1` 27/27·28, `original_bridge01` 20/20·21 — 전 세대 SHA256SUMS 전수 일치. `final_post_validation_step.pending_after_this_file=true`(OBS-01 순서).

## 7. 합성 통합 파이프라인 trial (`synthetic-pipeline-trial.json`)

- `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `synthetic_evidence.final_trust_verdict=PASS`.
- `final_acceptance_confirmed=true`, `final_acceptance_transaction_committed=true`, `final_acceptance_post_commit_reread_verified=true`, `final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_content_verified=true`.
- R8 수용 계약: `final_acceptance_post_read_evaluation.verified=true`, `separate_record_required=true`, `separate_record_present=true`, `separate_record_consistent=true`, `separate_lookup_state=SEPARATE_ROW_PRESENT`, `failures=[]`; `final_acceptance_post_state.confirmed=true`, 4검사 전부 true.
- `synthetic_only=true`, `real_execution=false`, `approval_issued=false`.

## 8. 의존성 매니페스트 (`execution-input-manifest.json`)

- R8 실행 의존 집합: AST import closure 9 + 명시 비-AST 3 = **12파일 / 525,831 B**, self-verification `ok=true`, issues `[]`.
- R7 → R8 동일 집합(AST 9 + 명시 3 = 12) 관계 기계 매핑, `r8_correction_tool_set`(검증·교정 도구 8파일, `TOOL_NOT_EXECUTION_INPUT`), 보존 참조 집합에 `r7_deliverable_35` 추가.

## 9. 산출물 목록 (`/workspace/downloads/iaas-real-execution-bridge-01-r8/`, 35파일)

- 보고/검증: `00-BRIDGE-01-R8-REPORT.md`, `final-validation.json`, `post-validation.json`, `execution-input-manifest.json`, `preservation-before.json`, `preservation-after.json`, `preservation-comparison.json`, `pre-fix-counterexamples-r8.json`, `synthetic-pipeline-trial.json`, `test-results.json`, `test-log.txt`, `requirements-trace.json`, `trace-consistency-check.json`, `SHA256SUMS.txt`
- 모듈: `bridge_approval.py`, `bridge_boundary.py`, `bridge_command_pins.py`, `bridge_dependency_manifest.py`, `bridge_evidence.py`, `bridge_ledger.py`, `bridge_manifest_verify.py`, `bridge_output_guard.py`, `bridge_phase_evidence.py`, `bridge_pipeline.py`, `bridge_precheck_guard.py`, `bridge_supervisor.py`, `bridge_test_child.py`
- 스크립트: `build_execution_dependency_manifest.py`, `capture_r8_preservation_snapshot.py`, `compare_r8_preservation.py`, `emit_synthetic_trial_artifact.py`, `finalize_r8_validation.py`, `post_validate_r8.py`, `reproduce_r8_prefix_counterexamples.py`, `run_bridge_r8_tests.py`

## 10. 한계·미확인 사항

- 본 작업은 합성·정적 검증 범위다. 실제 HK 승인 채널·외부 실행자·영속 원장 위치·L3 실측은 미확정이며, `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=False`, `PRE_A=NOT_RUN`, `EXECUTION=BLOCKED`, 실제 663건 `NOT_RUN`을 유지한다.
- `preservation` 대조는 전후 두 관측 시점의 파일별 SHA-256 동일성만 입증한다(연속 무변경 보증 아님, `proven_whole_period_no_change_warranty=false`).
- 평가기 단독 사용(`evaluate_final_acceptance_state`, `require_separate_record=False`)은 순수 평가 범위로 남아 있으며, 별도 행 없는 상태에서 `verified=True`를 반환할 수 있다. 이는 감사 수용 판정이 아니며 수용 소비자(recover·verify_integrity·파이프라인 사후 재조회)는 모두 `evaluate_final_acceptance_for_acceptance`를 사용한다.
- `REB7-N02` 대안 A(자동 삭제 포기·보존·보고)와 `REB7-N01` 활성 작업 단위 앵커 정책은 그대로 유지했다.
- `Pilot-018` 게시는 완료 보고 후 별도 게시 작업(승인에 따라)으로 진행한다.

---

## 회신 형식 (요청) — 맨 마지막 요약 JSON 블록

**기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라.**

구체적으로:

1. **본문 = 상세 기술 검토 보고서**: 회신 첫머리부터 사람이 읽는 상세 보고서를 작성해 주세요. ① 전체 판정과 근거, ② 지적 4건(`REB8-N01` Medium(유일 차단) · `REB8-OBS-01`·`REB8-OBS-02`·`REB8-OBS-03` Low) 재판정 표(항목·판정·근거·확인 파일·행·수치), ③ `R8-A`~`R8-C` 트랙별 확인 결과, ④ 244개 시험(기존 238 + R8 신규 6: `R8-FA-01~03`·`R8-REC-01`·`R8-OWN-01`·`R8-POST-01`) 재검증 결과(통과 확인·미흡 항목), ⑤ 교정 전 반례 4/4 재현 타당성 확인, ⑥ R8 합성 통합 파이프라인·`RI-01~10` 검토 결과, ⑦ 10개 핵심 검토 항목(`focus_reviews`)별 검토 결과, ⑧ 보존 835엔트리 `0/0/0`·관측 범위(시험 구간/모든 산출물 후 마지막 `FINAL_835_POST_VALIDATION` 관측)·`final_exit_success`·`R2 08:49 KST 사고 기록 보존 + R3/R4/R5/R6/R7/R8 신규 사고 0건`·R3 시작 시각 정오표(13:01:15→13:01:11 KST)·R4 N06 계측 필드 정오표 유지·종료 코드 계약·기대값 재검토 명시(`OUT-09` rc 1 포함)·R7 정책(활성 앵커·대안 A fail-safe) 유지·경계(`d03_isolated`, `/workspace/dart` 무변경, 실제 663건 `NOT_RUN`, `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=False`, `PRE_A=NOT_RUN`, `EXECUTION=BLOCKED`) 확인, ⑨ 원문 코드·JSON 대조 근거(파일:행 인용), ⑩ 잔여·신규 결함 목록(ID·심각도·요약·근거), ⑪ 미확인·경계 표기 검토, ⑫ 권고 조치를 **생략·요약 없이 전부** 적어 주세요. 표·근거 인용·판정 이유를 빠뜨리지 말아 주세요.
2. **맨 마지막 = 기계 검증용 요약 JSON 블록 하나**: 상세 보고서 본문이 끝난 뒤, 문서의 **맨 마지막**에 ```` ```json ... ``` ```` 코드 블록 **하나**를 두고 그 안에 아래 형식의 JSON 객체 **하나**를 넣어 주세요. 이 블록이 Pickle 수신 검증기의 파싱 대상입니다.

요약 JSON 필수 필드 (`IAAS-ASTRA-REPLY-V1`):

- `transport_version`: `"IAAS-ASTRA-REPLY-V1"`
- `case_id`: `"IAAS-BRIDGE-01-R8-PILOT-018"`
- `pilot_id`: `"IAAS-BRIDGE-01-R8-PILOT-018"`
- `work_unit`: `"IAAS-REAL-EXECUTION-BRIDGE-01-R8"`
- `in_reply_to`: `"IAAS-REAL-EXECUTION-BRIDGE-01"`
- `reply_to_message_id`: `"MSG-b89d13f97594aed9bacc30689ffa68e1"` (`00-CASE-MANIFEST.json`의 `message_id` 값)
- `round`: `9` (BRIDGE-01 스레드 — Handover v14.8 `FAIL — LIMITED FINAL CORRECTION REQUIRED` 이후 R8 재검토 라운드)
- `auditor`: `"ASTRA"`
- `manifest_sha256`: `00-CASE-MANIFEST.json` **파일 바이트 그대로**의 SHA-256 (64자리 소문자 hex)
- `verdict`: `"PASS"`(R8 교정이 요구를 충족·결함 해소) / `"FAIL"`(미흡·결함 잔존) / `"BLOCK"`(파일을 읽지 못함 — GitHub 본문 접근 차단 시)
- `rationale`: 전체 판정 이유 1문장 이상
- `finding_reassessment`: **4개 항목** 배열 — `REB8-N01`, `REB8-OBS-01`, `REB8-OBS-02`, `REB8-OBS-03`. 각 원소: `{"id": "REB8-N01", "verdict": "CLOSED|PARTIAL|OPEN|NOT_VERIFIED", "summary": "재판정 요약", "evidence_ref": "확인한 파일·행·수치"}`
- `test_verification`: 객체 하나 — `{"total": 244, "verified_pass": <int>, "verified_fail": <int>, "failed_test_ids": [<실패 시험 id>], "preserved_238_ids_preserved": <bool>, "summary": "...", "evidence_ref": "..."}` (244 시험 재검증 집계)
- `pre_fix_repro_verification`: 객체 하나 — `{"total": 4, "verified_reproduced": <int>, "failed_repro_ids": [<재현 안 된 id>], "summary": "...", "evidence_ref": "..."}` (교정 전 반례 4건 재현 확인)
- `focus_reviews`: 객체 하나에 아래 **10개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}` — 키: `separate_record_acceptance_contract_review`, `encode_before_open_fd_lifecycle_review`, `final_exit_decision_conjunction_review`, `non_object_recover_structured_response_review`, `fa05_real_integrity_verification_review`, `expectation_revision_transparency_review`, `prior_invariant_retention_review`, `synthetic_pipeline_r8_review`, `preservation_835_and_incident_record_review`, `regression_and_trace_consistency_review`
- `artifacts_verified`: 읽고 확인한 파일의 `{"artifact_id", "sha256"}` 목록 — 값은 `00-CASE-MANIFEST.json`의 `files[]` 사용(예: `REQUEST` = 이 문서, `bridge-01-r8/00-BRIDGE-01-R8-REPORT.md`, `bridge-01-r8/test-results.json`, `bridge-01-r8/bridge_ledger.py`, `bridge-01-r8/bridge_pipeline.py`, `bridge-01-r8/bridge_output_guard.py`, `bridge-01-r8/post_validate_r8.py`, `bridge-01-r8/post-validation.json`, `bridge-01-r8/execution-input-manifest.json`, `bridge-01-r8/pre-fix-counterexamples-r8.json`, `bridge-01-r8/synthetic-pipeline-trial.json`, `bridge-01-r8/preservation-comparison.json` 등). 최소한 `REQUEST`와 `bridge-01-r8/00-BRIDGE-01-R8-REPORT.md`를 포함해 주세요.
- `findings`: 발견 사항 배열 (없으면 `[]`). 각 원소: `{"id", "severity": "Critical|High|Medium|Low|Info", "summary", "evidence_ref"(선택)}`
- `additional_material_requests`: 추가 자료 요청 배열 (없으면 `[]`). 각 원소: `{"request_id", "paths", "reason"}`
- `approval_issued`: **항상 `false`** — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `issued_at_utc`: 회신 시각 UTC (예: `2026-12-30T13:30:00Z`)
- (권장, 선택) `track_review`(R8-A~R8-C), `recommended_disposition`, `verification_scope`, `preservation_review`, `handover` — 이전 회신과 같은 형식의 참고 블록

요약 JSON 골격(값은 직접 확인해서 채웁니다):

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-BRIDGE-01-R8-PILOT-018",
  "pilot_id": "IAAS-BRIDGE-01-R8-PILOT-018",
  "work_unit": "IAAS-REAL-EXECUTION-BRIDGE-01-R8",
  "in_reply_to": "IAAS-REAL-EXECUTION-BRIDGE-01",
  "reply_to_message_id": "MSG-b89d13f97594aed9bacc30689ffa68e1",
  "round": 9,
  "auditor": "ASTRA",
  "manifest_sha256": "<00-CASE-MANIFEST.json 바이트의 SHA-256>",
  "verdict": "PASS",
  "rationale": "...",
  "finding_reassessment": [
    {"id": "REB8-N01", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB8-OBS-01", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB8-OBS-02", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB8-OBS-03", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."}
  ],
  "test_verification": {
    "total": 244,
    "verified_pass": 244,
    "verified_fail": 0,
    "failed_test_ids": [],
    "preserved_238_ids_preserved": true,
    "summary": "...",
    "evidence_ref": "..."
  },
  "pre_fix_repro_verification": {
    "total": 4,
    "verified_reproduced": 4,
    "failed_repro_ids": [],
    "summary": "...",
    "evidence_ref": "..."
  },
  "focus_reviews": {
    "separate_record_acceptance_contract_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "encode_before_open_fd_lifecycle_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "final_exit_decision_conjunction_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "non_object_recover_structured_response_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "fa05_real_integrity_verification_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "expectation_revision_transparency_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "prior_invariant_retention_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "synthetic_pipeline_r8_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "preservation_835_and_incident_record_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "regression_and_trace_consistency_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  },
  "artifacts_verified": [
    {"artifact_id": "REQUEST", "sha256": "<01-REVIEW-REQUEST.md의 sha256>"},
    {"artifact_id": "bridge-01-r8/00-BRIDGE-01-R8-REPORT.md", "sha256": "<해당 파일 sha256>"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2026-12-30T13:30:00Z"
}
```

> GitHub 본문 접근이 차단되어(`verdict: "BLOCK"`) HK의 단일 원문 번들(`all38.zip` 등) 병행 전달분으로 검토를 진행한 경우에도 같은 형식으로 회신해 주시고, `rationale`에 어떤 경로로 파일을 수신했는지 적어 주세요.
