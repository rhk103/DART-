# 01 — IAAS 실제 실행 브릿지 R6 (`IAAS-REAL-EXECUTION-BRIDGE-01-R6`) 독립 기술 검토 요청서 (`IAAS-BRIDGE-01-R6-PILOT-016`)

- 케이스 ID: `IAAS-BRIDGE-01-R6-PILOT-016` · 파일럿 ID: `IAAS-BRIDGE-01-R6-PILOT-016` · 작업 단위: `IAAS-REAL-EXECUTION-BRIDGE-01-R6` — Astra Handover v14.5 (`FAIL — TARGETED R6 CORRECTION REQUIRED`, `REB6-N01` High · `REB6-N03` High · `REB6-N02` Medium · `REB6-N04` Medium · `REB6-OBS-01` Low 비차단) 대응 `R6-A~R6-C` 제한 번들 교정 + 합성 통합 검증(R6) **35파일** 독립 검토 의견 요청
- 검토 단위: `IAAS-REAL-EXECUTION-BRIDGE-01-R6` (상시 연동 승인 `IAAS-EARLY-INTEROP-L1-PILOT-001` 범위 내) · 최종 승인자: `HK`(단독) · **`approval_issued: false`** · **`REAL_EXECUTION_LAYER_READY=False`** · **`PRE_A=NOT_RUN`** · **`EXECUTION=BLOCKED`** · **`d03_isolated: true`** · **`d03_mixed: false`** · **`iaas_only: true`** · **`execution_count: 0`** · **`real_regression_663_executed: 0`**
- 회신 대상(`in_reply_to`): `IAAS-REAL-EXECUTION-BRIDGE-01` (Astra **Handover v14.5**, `IAAS-BRIDGE-01-R5-PILOT-015` Round 6 판정 **`FAIL — TARGETED R6 CORRECTION REQUIRED`** — 선행 5건 중 `3 CLOSED`(`REB5-N01`·`REB5-OBS-02`·`REB5-OBS-03`)·`2 PARTIAL`(`REB5-N02`·`REB5-OBS-01`), 신규 High 2건 `REB6-N01`·`REB6-N03` · Medium 2건 `REB6-N02`·`REB6-N04` · 비차단 관찰 1건 `REB6-OBS-01` · 신규 Critical 0건; 회신 원문 `/workspace/iaas-interop/inbox/IAAS-BRIDGE-01-R5-PILOT-015-R6/reply-raw.txt`, 129,301B, 2,735행, SHA-256 `6a1a82eb5fa8740ae5554cafe4fcff6082a0404752d9b555cb474bc1622ce631`)
- **이 요청은 실제 실행 브릿지(`BRIDGE-01`) 스레드의 R6 재검토(round 7)입니다.** READINESS-01 스레드(Round 5 `PASS`로 종결)나 실행 제어 계층 EL-R1 스레드(`CB-FINAL Pilot-005 = PASS`로 종결)의 연장 라운드가 아니며, `D-03` 감사와도 무관합니다.
- 승인 참조: HK `#179503`(선택 카드 응답 — "① `IAAS-REAL-EXECUTION-BRIDGE-01-R6` 제한 교정 착수 (`R6-A~C` 일괄 교정, 기존 765엔트리 보호, 완료 시 `Pilot-016` 자동 게시)") · HK `#179330` · HK `#179326` · HK `#179141` · HK `#179137` · HK `#178946` · HK `#178936` · HK `#178608` · HK `#178255` · HK `#178502` · HK `#176057`(감사자료 전용 `rhk103/DART-` 완료 시 자동 게시 지시)
- 생성: 2026-12-30T10:24:51Z · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 중계: `HK`
- `message_id`: `MSG-49e4206ce1ae70e49a49aee10552ef1e` (`00-CASE-MANIFEST.json`의 `message_id`와 동일)
- 이 폴더의 `bridge-01-r6/` **35파일**은 R6 산출물 **원본 바이트 그대로**입니다(`bridge-01-r6/SHA256SUMS.txt` **34/34 OK**, 자기 제외·비순환; 상위 `SHA256SUMS.txt` **37/37 OK** = 제어 2파일 + `bridge-01-r6/` 35파일, 자기 제외·비순환). 승인 발급은 하지 않으며, **검토 의견만** 회신해 주세요.
- 이 게시물은 **IAAS 전용**입니다(`D-03` 감사 폴더·산출물과 무관·미혼합, `d03_isolated: true`, `d03_mixed: false`).
- 이 폴더를 추가하는 커밋의 부모는 `b7bcbc0f35e047aa045d16ffeb8e8bb48d13fdfb`(현재 `main` HEAD = 직전 IAAS 게시물 `iaas-bridge-01-r5-pilot-015/`, 무수정)입니다. 같은 `BRIDGE-01` 스레드 R5 게시물이 곧 부모 커밋이며, 이전 `iaas-*`·`d03-*` 폴더들은 수정·삭제하지 않습니다.
- **링크는 커밋 고정 `raw` URL만 사용합니다**(일반 `github.com` 폴더 화면(`tree`) 링크는 쓰지 않습니다).

## 0. 목적과 회신 요청 (요약)

1. Astra Handover v14.5(`IAAS-BRIDGE-01-R5-PILOT-015` Round 6 판정 **`FAIL — TARGETED R6 CORRECTION REQUIRED`**)의 신규 지적 **`REB6-N01`**(High) · **`REB6-N03`**(High) · **`REB6-N02`**(Medium) · **`REB6-N04`**(Medium)과 비차단 관찰 **`REB6-OBS-01`**(Low) 전부에 대응해 `IAAS-REAL-EXECUTION-BRIDGE-01-R6`를 제한 번들 교정(`R6-A~R6-C`)으로 완료했습니다. `REB6-N01`·`N02`(파일 객체 변경 권한과 생성 기록 분리, 실패 정리 비교↔삭제 일체성)와 `REB6-N03`·`N04`(최종 수용 사후 재조회 내용 검증 분리, 회복 사유 전파) 및 `REB6-OBS-01`(사건 순번 계약 명료화)이 결함 원인을 실제로 제거했는지 원문 코드·JSON·문서 기준으로 독립 재검토해 주세요. 각 지적은 `CLOSED` / `PARTIAL` / `OPEN` / `NOT_VERIFIED` 중 하나로 판정해 주세요.
2. 특히 아래 **10가지 핵심 검토 항목**(`focus_reviews`)을 중점 확인해 주세요: ① **작업 단위 소유권 레지스트리 기반 교체 게이트**(R6-A · `REB6-N01` — `bridge_output_guard.py` `_OWNED_FILE_IDENTITIES`가 배타 생성 성공 직후 `(path, dev, ino, work_unit_id)`를 기록하고 `guarded_replace_text()`는 레지스트리 일치 시에만 교체 허용; 호출자 `owned_identity`는 `AUXILIARY_ONLY_NOT_OWNERSHIP`로 소유권 증거에서 완전 제외; `WRITE_REPLACE_OWNERSHIP_UNCONFIRMED`·`_OTHER_WORK_UNIT`·`_MISMATCH`·`_MISMATCH_AFTER_OPEN`; `REPLACE_OWNERSHIP_POLICY`; **`OUT-14` 기대값 명시 재검토**: R5 `caller_identity_allowed` 긍정 기대 → R6 `caller_identity_alone_refused` 거부 기대로 변경, 같은 시험 ID 유지; R6-OWN-01~05), ② **실패 정리 비교↔삭제 일체성**(R6-A · `REB6-N02` — `_open_parent_dirfd`(O_RDONLY|O_DIRECTORY|O_NOFOLLOW)로 부모 고정, `_cleanup_created_file`이 dirfd 기준 `lstat` → `O_NOFOLLOW` 재오픈 fd `fstat` 신원 대조 → 같은 dirfd 격리명(`.iaas-r6-cleanup-<pid>-<rand>.tmp`) `renameat` → 격리 항목 `O_NOFOLLOW` 재오픈·fd 신원 재검증 → 검증된 항목만 `unlinkat(dir_fd)` 및 fd link-count 감소 확인; 신원 불일치 시 원경로 복원·보존(`PRESERVED_OBJECT_IDENTITY_MISMATCH_AT_QUARANTINE`, `quarantine_restored=true`, `removed=false`, `residual_preserved=true`); dirfd/재검증/격리/해제 불가 시 삭제 포기·잔존 보존; `FILE_OBJECT_CLEANUP_POLICY`; R6-CLN-01~03), ③ **사후 조회 성공과 내용 검증 성공 분리**(R6-B · `REB6-N03` — `bridge_pipeline.evaluate_final_acceptance_post_state(post_fa_state)`: `confirmed is True` AND `checks` 비어있지 않고 전건 `True` AND 필수 4검사 존재 AND `mismatch_reasons` 공백일 때만 `verified`; 조회 성공·내용 불일치는 `POST_COMMIT_REREAD_MISMATCH`(기록 부재 `POST_COMMIT_REREAD_RECORD_ABSENT`)로 명시하고 `final_acceptance_post_commit_reread_verified=false`·`final_acceptance_content_verified=false`·`final_acceptance_confirmed=false`·`final_acceptance_requires_independent_reverification=true`·`blocking_reasons=[FINAL_ACCEPTANCE_POST_COMMIT_REREAD_CONTENT_MISMATCH]`, commit 사실·기록 생성은 보존; 조회 예외는 `POST_COMMIT_REREAD_UNCONFIRMED`; fault 2종(`FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_STATE_MISMATCH`, `FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_CHECKS_FALSE`); **`FT-14` 기대값 명시 재검토**: 사후 조회 예외 케이스 `final_acceptance_confirmed` R5 `true` → R6 `false`(commit·기록 true 보존), 같은 ID에 내용 불일치·검사 실패 하위 사례 2종 추가; R6-FA-01~05), ④ **회복의 기록 부재 vs 내용 불일치 구분 전파**(R6-B · `REB6-N04` — `bridge_ledger.recover()` `COMPLETED` 분기가 `final_acceptance_state()`의 실제 반환을 그대로 전파: 부재 `record_present=false`·`FINAL_ACCEPTANCE_CONFIRMED_RECORD_ABSENT`·`reason_class=RECORD_ABSENT`·`operator_followup=INDEPENDENT_RECORD_ABSENCE_CONFIRMATION_REQUIRED`, 내용 불일치 `record_present=true`·`FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH`·`reason_class=RECORD_CONTENT_MISMATCH`·`final_acceptance_mismatch_reasons`·`final_acceptance_checks`·`operator_followup=INDEPENDENT_LEDGER_CONTENT_INVESTIGATION_REQUIRED`, action 분리; 정상 확정 `ALREADY_COMPLETED_REFUSE_RERUN` 유지; 두 비정상 모두 완료 수용 거부·자동 재실행 금지·승인 재사용 금지; R6-REC-01~03), ⑤ **사건 순번 계약 명료화**(R6-C · `REB6-OBS-01` — `bridge_phase_evidence.STAGE_TIME_RELATION_CONTRACT`·`bridge_approval.tie_break_policy`에 `canonical_event_sequence_source=VERIFIED_STAGE_EVENTS_ARRAY_POSITION`, `explicit_seq_field_policy=OPTIONAL_AUXILIARY_IF_PRESENT_MUST_EQUAL_ARRAY_POSITION`, `explicit_seq_field_required=false`, `tie_break_sequence_definition` 명시; `verify_chain`이 명시 `seq` 존재 시 정수(bool 제외)·배열 위치 일치 검사, 불일치 시 `STAGE_EVENT_SEQ_FIELD_MISMATCH`·`order_proven=false`; 동률 증명은 검증된 배열 위치(0-기반)를 정식 순번으로 사용하고 증명 레코드에 `sequence_source`·명시 필드 존재/값 기록; R6-SEQ-01), ⑥ **`OUT-14`·`FT-14` 기대값 재검토 명시**(R6 인계 요구 — `OUT-14`·`FT-14`의 의미 있는 기대값 변경과 `FT-13`·`OUT-15` 보강, 설명·총수·의존성 키 갱신을 투명 명세; 204개 기존 시험 ID 전원 유지·신규 17개 추가로 총 221; `test-results.json`·`requirements-trace.json`·보고서 §4.2), ⑦ **R5 계약 유지 확인**(R5 4항목 확정 행 교차검증·승인 연결 5사건 체인·동률 증명·`recover/verify_integrity` 동일 판정·`auto_rerun_allowed=false`·`approval_reuse_allowed=false`·영속 GO 검증·`exit 0/2/78` 계약·R4 N06 정오표 분리·R3 시작 시각 정오표의 무수정 보존), ⑧ **R6 합성 통합 파이프라인**(`synthetic-pipeline-trial.json` — `execution_id=EXEC-SYNTH-TRIAL-R6`, `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `ledger_events` 마지막 `FINAL_ACCEPTANCE_CONFIRMED`(seq 11), `final_acceptance_post_read_evaluation.verified=true`(checks 4/4), `final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_content_verified=true`, `final_acceptance_transaction_committed=true`, `go_persistent_verification.ok=true`, 봉인·독립 비교 `all_match=true`), ⑨ **보존 765·사고 기록·경계**(765엔트리 / 35,766,635B `0/0/0`, 시험 구간 19:09:14~19:13:11 KST 237초 + 별도 사후 대조 `post-validation.json` 19:09:14~19:13:15 KST, 08:49 KST R2 R1 4파일 덮어쓰기 사고 기록 보존 + **R3·R4·R5·R6 신규 사고 0건**, R3 시작 시각 정오표 13:01:15→13:01:11 KST 원본 무수정, R4 N06 정오표 R5 기록 유지, `d03_isolated`, 실제 제품 663건 0회, `approval_issued=false`·`REAL_EXECUTION_LAYER_READY=False`·`PRE_A=NOT_RUN`·`EXECUTION=BLOCKED`), ⑩ **회귀·추적 정합성**(교정 전 반례 5/5, 전체 시험 221/221(기존 204 ID 전원 보존 + R6 신규 17: `R6-OWN-01~05`·`R6-CLN-01~03`·`R6-FA-01~05`·`R6-REC-01~03`·`R6-SEQ-01`), `trace-consistency-check.json` `all_consistent=true`, 요구 키 205개, 카운터 출처 4분류).
3. **회신 형식**: 기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라. 요약 JSON 블록에는 `finding_reassessment`(`REB6-N01`·`REB6-N02`·`REB6-N03`·`REB6-N04`·`REB6-OBS-01` = 5항목), `test_verification`(221 시험 재검증 집계, `preserved_204_ids_preserved`), `pre_fix_repro_verification`(5건 재현 집계), `focus_reviews`(10개 핵심 검토 항목)를 포함해 주세요. 전체 형식은 이 문서 맨 끝 **「회신 형식 (요청)」** 절에 있습니다.
4. **GitHub 본문 접근 차단 시 병행 전달**: 이 문서나 `00-BRIDGE-01-R6-REPORT.md` 본문을 GitHub raw URL로 읽지 못하는 상황이면(`BLOCK`), HK가 게시본 38파일 전체를 담은 **단일 원문 번들**(`all38.zip`, 게시 파일과 바이트 동일)로 병행 전달할 수 있습니다. GitHub 접근이 가능하면 이 문서의 커밋 고정 raw URL을 기준으로 검토해 주세요.

이 요청은 **독립 기술 검토 의견 수집**용입니다. 승인 발급, 실제 제품 663건 실행, 운영 권한 확대, 게이트 상태 승격은 요청 범위가 아닙니다. R6 산출물은 **실제 실행 권한이 아니며**, 실제 제품 `663건`은 `NOT_RUN`(실행 0회), `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=False`, `PRE_A=NOT_RUN`, `EXECUTION=BLOCKED` 상태를 유지합니다.

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 hk가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다. `00-CASE-MANIFEST.json`의 `files[]`에도 파일별 `raw_url`과 `sha256`이 들어 있습니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-CASE-MANIFEST.json` (매니페스트) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r6-pilot-016/00-CASE-MANIFEST.json` |
| `01-AUDIT-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r6-pilot-016/01-AUDIT-REQUEST.md` |
| `SHA256SUMS.txt` (제어 2파일 + `bridge-01-r6/` 35파일 = 37줄 체크섬, 자기 제외 비순환, 37/37 OK) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r6-pilot-016/SHA256SUMS.txt` |

### 1.2 `bridge-01-r6/` — `IAAS-REAL-EXECUTION-BRIDGE-01-R6` 35파일 (원본 그대로, 2,059,765B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r6-pilot-016/bridge-01-r6/<경로>`

| 파일 | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `bridge-01-r6/00-BRIDGE-01-R6-REPORT.md` | 32,756 | `21fd654bac678c03586341bb3c29d2d1e47b58c8b13f54985d025df9e218b465` | R6 종합 보고서 (REB6-N01~N04·OBS-01 대응표·R6-A~C·교정 전 반례 5/5·221/221·R6 합성 파이프라인·보존 765 0/0/0·사후 대조·OUT-14/FT-14 기대값 재검토·한계) |
| `bridge-01-r6/SHA256SUMS.txt` | 3,097 | `b3b577cc94d7e6b8d1ea924b8e0e5885ba689d744ef063087ed181c60a47e3d7` | bridge-01-r6 34파일 체크섬 목록 (자기 제외, 비순환, 34/34 OK; 원본 그대로) |
| `bridge-01-r6/bridge_approval.py` | 78,122 | `d54f6ea960da6bf40049007c94d4914231ee77b714b3a17a23b7fe43598e8fa2` | R6-C 승인 검증기 (동률 순번 계약 명료화: 검증된 배열 위치 정식·명시 seq 선택적 보조·존재 시 정수·위치 일치 필수, tie_break_policy·STAGE_TIME_RELATION_CONTRACT 갱신) |
| `bridge-01-r6/bridge_boundary.py` | 21,337 | `14d4b5a9bd6f9962436e1e7e0221999c556342578759b69026e21b67ff97b97c` | R6-A 출력/임시 루트·보호 목록 갱신 (R5 산출물·R5 임시 루트 포함, 765 대상) |
| `bridge-01-r6/bridge_command_pins.py` | 14,848 | `49d415741954430effb16e767229f7bec22ca43cc6e61dc7e04938ada1cea6cf` | R2-D 단일 신뢰 앵커 (변경 없음, 회귀 유지) |
| `bridge-01-r6/bridge_dependency_manifest.py` | 25,975 | `557329425502dcbb9cfe4c6c4e9b6783ff230f604d60b8055b4f65eb3a60c295` | R6 의존성 매니페스트 빌더 (r6_execution_dependency_set·CB-FINAL 3집합·AST 9/관리 12·r5_12_vs_r6_12 관계) |
| `bridge-01-r6/bridge_evidence.py` | 12,479 | `3727839aa963de5cc308e70b3073515dfbf802280193017f7d9b9ed943e08708` | 증거 조립·검증 (R2 코드 유지, 회귀 기준) |
| `bridge-01-r6/bridge_ledger.py` | 74,931 | `7aaee392d6ba106739a262f91df75a03ed9c92d382b94909258de2cab62e4688` | R6-B 원장 (recover()가 final_acceptance_state() 실제 반환 전파: RECORD_ABSENT vs RECORD_CONTENT_MISMATCH + 사유·검사·후속조치 분리, R5 4항목 교차검증 유지) |
| `bridge-01-r6/bridge_manifest_verify.py` | 15,329 | `f2ff083401a55e283c23a7b1853cd4022a74d4a0a06393913bd3ecc4035dd812` | R1-F 매니페스트 검증기 (변경 없음, 회귀 유지) |
| `bridge-01-r6/bridge_output_guard.py` | 48,284 | `43dfa9ce6ab7f755e196d08274e72a0b4673163f3e3577b04760c8d4802df458` | R6-A 출력 루트 강제 가드 (_OWNED_FILE_IDENTITIES 작업 단위 소유권 레지스트리·guarded_replace_text 레지스트리 전용 게이트·_open_parent_dirfd/_cleanup_created_file dirfd O_NOFOLLOW→격리→fd 재검증→unlinkat·REPLACE_OWNERSHIP_POLICY·FILE_OBJECT_CLEANUP_POLICY·R2 사고 기록·EXIT_CODE_CONTRACT) |
| `bridge-01-r6/bridge_phase_evidence.py` | 35,017 | `23a1e0b53d1c594098ba09a955d12bd5ce3af0c5b6ab06308590623b28c6f807` | R6-C 사건 순번 계약 (PHASE_SEQUENCE 5단계 유지·STAGE_TIME_RELATION_CONTRACT canonical_event_sequence_source=VERIFIED_STAGE_EVENTS_ARRAY_POSITION·explicit_seq_field_policy) |
| `bridge-01-r6/bridge_pipeline.py` | 80,061 | `9c10c9aa35b02945bf729c0cbf0e6b985086070bc34c50779c7f57e98b35d799` | R6-B 파이프라인 (evaluate_final_acceptance_post_state — 조회 성공≠내용 검증 성공, POST_COMMIT_REREAD_MISMATCH/RECORD_ABSENT/UNCONFIRMED 분리, commit 사실 보존, FAULT 2종 추가) |
| `bridge-01-r6/bridge_precheck_guard.py` | 42,728 | `4395e87f93a2310bce768a34cb7ba91bba5fd9777904da9112b0a1776bcdf7c8` | R1-D 사전검사 완전성 (변경 없음, 회귀 유지) |
| `bridge-01-r6/bridge_supervisor.py` | 50,078 | `e9625e6e6bad6f1ea2a2ceedc784e710fbb8529c8e0a8b9cbcbe55d4fbe8a39d` | R4-E Supervisor auto_rerun_allowed=false·approval_reuse_allowed=false 상시 (변경 없음, 회귀 유지) |
| `bridge-01-r6/bridge_test_child.py` | 4,938 | `1131c37ab3b112a0f21f407a1ede8159ec61be3bb9cb0db7aa5021505ce9b0a7` | 합성 시험 자식 (제품 아님; R6 경로·설명 문자열만 갱신) |
| `bridge-01-r6/build_execution_dependency_manifest.py` | 2,069 | `09e69dfdde6a53065fb47b9653d4385ac7f9db245f707b51ac5cdf25fa58586c` | R6 의존성 매니페스트 빌더·자기검증 (guarded_create_text 전용 생성) |
| `bridge-01-r6/capture_r6_preservation_snapshot.py` | 13,002 | `d3c1a5b30223a1d1fa59c2f3908f2dff55857f5178663b78bab4d6093b86b5fb` | R6 보존 스냅샷 캡처 스크립트 (765 엔트리, guarded_create_text) |
| `bridge-01-r6/compare_r6_preservation.py` | 12,065 | `8a1eb6c43ed92447a6ec82a72c1e3562e5a4864885658ae9426eea5889e34e0e` | R6 보존 전후 대조 스크립트 (시험 구간 관측·observation_stage_separation·claim_scope) |
| `bridge-01-r6/emit_synthetic_trial_artifact.py` | 9,288 | `3a22be83e3c0b926cacc155032ccf8d53232bf27deaa36262d2550edb43d12c6` | R6 합성 통합 1회 시험 산출물 생성 스크립트 |
| `bridge-01-r6/execution-input-manifest.json` | 26,331 | `7a07dd066fd3f1e26e267b08387622c5b26ccd4dde8deec9a0a3e3e9cfde22a7` | R6 최신 실행 의존성 매니페스트 (schema reb.r6.execution-input-manifest.1, AST 9 + 명시 3 = 12파일/478,152B, CB-FINAL 3집합, r3_dependency_relationship) |
| `bridge-01-r6/final-validation.json` | 14,581 | `ae3bd83c644a4870f8055249c08e07e396ac8e543e2fb031bafae08e17d58192` | 최종 검증 (전 파일 UTF-8·임시 잔존 0·보존 765 동일·시험 221/221·원본 20/20·R1 27/27·R2 31/31·R3 34/34·R4 34/34·R5 36/36, all_valid=true) |
| `bridge-01-r6/finalize_r6_validation.py` | 24,021 | `809b4312be7bf6214fb75546c32c70c0fcfbe605db5eb7552a306b572eebae10` | 최종 검증 스크립트 (guarded_create_text) |
| `bridge-01-r6/post-validation.json` | 6,268 | `2bd47f09730ba7ca95f3c47fc6e394e2bafa36845aefbb777ac6818d742989f7` | 최종 765엔트리 별도 사후 대조 (시험 단계와 분리된 별도 산출물, 0/0/0, all_identical=true) |
| `bridge-01-r6/post_validate_r6.py` | 8,610 | `90634710be53737335ff539a6250f2039264ac94557d2d7af20f9dc0c8d5140f` | 최종 765 사후 대조 스크립트 (별도 단계, guarded_create_text 전용 생성) |
| `bridge-01-r6/pre-fix-counterexamples-r6.json` | 6,220 | `e9221cd969bf0578d036d5e302cd7c8fbc0cd84f336f57037761e9414261f05d` | 교정 전 반례 재현 5/5 결과 (REB6-N01~N04·OBS-01, R5 37파일 36/36·R4 34/34·R3 34/34·R2 31/31·R1 27/27 해시 일치, r5_originals_untouched=true) |
| `bridge-01-r6/preservation-after.json` | 284,236 | `60408abcd5516166d6be885ecd0787d242d2767c2e050b4ef1b7cce38bd3faf4` | 보존 대상 R6 작업 후 SHA-256 스냅샷 (765 엔트리) |
| `bridge-01-r6/preservation-before.json` | 284,236 | `e999365680c4352957f6eef1022707ab5e820d48f5cae8a9c8f138a7974fb37e` | 보존 대상 R6 작업 전 SHA-256 스냅샷 (765 엔트리) |
| `bridge-01-r6/preservation-comparison.json` | 10,823 | `c4ff3b8935f6f7862b2b4118fadf0bb14805d8625e88bf7d7dcf3b8742881064` | 보존 전후 대조 결과 (765엔트리 35,766,635B, 0/0/0, observation_window 237초·claim_scope·stage separation) |
| `bridge-01-r6/reproduce_r6_prefix_counterexamples.py` | 30,497 | `41973e15fa579dbd4b9d4f698553db3d97659aaa0b6819af35a452b3434a754f` | 교정 전 반례 재현 스크립트 (R5 읽기 전용 import) |
| `bridge-01-r6/requirements-trace.json` | 43,992 | `6647c38fd28a1084eb0f24bc7a5d7d6714079051d9d3c2659dcdd7780a157d85` | 요구사항↔시험 추적표 (요구 키 205개·시험 221건, REB6-N01~N04·OBS-01·R6-* 포함) |
| `bridge-01-r6/run_bridge_r6_tests.py` | 444,204 | `335bce4e151d07e4261039b6c9d39888e56784e0e241362ce038fe45cb190580` | 221 시험 실행기 (기존 204 + R6 17 OWN/CLN/FA/REC/SEQ, --output-root 가드, 감사 훅, 카운터 출처) |
| `bridge-01-r6/synthetic-pipeline-trial.json` | 46,906 | `3fc87405e372b1e7f4df648cdd8ddf1e5f6f7eb4d4fc7b70371e0d1a5154aea2` | R6 합성 통합 파이프라인 1회 시험 요약·합성 증거·봉인 영수증·FINAL_ACCEPTANCE_CONFIRMED 기록·사후 재조회 내용 검증 상태 |
| `bridge-01-r6/test-log.txt` | 27,202 | `cc4e2a05498115ac03c2513d171722b42c3984a65f7d07b4851f3d9b7fb4608a` | 221 시험 로그 (PASS/FAIL, 19:12:11~19:13:01 KST) |
| `bridge-01-r6/test-results.json` | 224,608 | `5ffc09672617549c273060cb1582b09d6e6e579fe1212492349fd8d23bf9073d` | 221/221 PASS · 0 FAIL 시험 결과 JSON (카운터 전부 0, counter_provenance 4분류, synthetic_only=true) |
| `bridge-01-r6/trace-consistency-check.json` | 626 | `c5632f2abd5248f561b865b7b8a810e6e658658836dcb43f4736f50acf8da444` | 추적 정합성 검사 (계획 221=결과 221=추적 221, preserved_204_ids_present, r6_new_ids_present, all_consistent=true) |

### 1.3 먼저 읽을 순서 (권장)

1. `bridge-01-r6/00-BRIDGE-01-R6-REPORT.md` — R6 종합 보고서 (`REB6-N01~N04`·`OBS-01` 대응표·`R6-A~C`·교정 전 반례 5/5·221/221·R6 합성 파이프라인·보존 765 0/0/0·사후 대조·한계; 이 요청서 §5에 원문 그대로 수록)
2. `bridge-01-r6/pre-fix-counterexamples-r6.json` · `bridge-01-r6/synthetic-pipeline-trial.json` — 교정 전 반례 재현 5/5(R5 37파일 36/36·R4 34/34·R3 34/34·R2 31/31·R1 27/27 해시 일치) · R6 합성 통합 파이프라인 1회 시험 요약·합성 증거·봉인 영수증·사후 재조회 내용 검증 상태
3. `bridge-01-r6/test-results.json` · `bridge-01-r6/test-log.txt` · `bridge-01-r6/requirements-trace.json` · `bridge-01-r6/trace-consistency-check.json` — 221/221 시험 결과·로그·추적표(요구 키 205개)·정합성 검사
4. `bridge-01-r6/bridge_output_guard.py` — R6-A 출력 루트 강제 가드(`_OWNED_FILE_IDENTITIES` 작업 단위 소유권 레지스트리·`_open_parent_dirfd`·`_cleanup_created_file` dirfd `O_NOFOLLOW`→격리→fd 재검증→`unlinkat`·`guarded_create_text`/`guarded_create_bytes`/`guarded_replace_text` 레지스트리 전용 게이트·`verify_open_file_object`·`REPLACE_OWNERSHIP_POLICY`·`FILE_OBJECT_CLEANUP_POLICY`·`EXIT_CODE_CONTRACT`·`R2_WRITE_INCIDENT_RECORD`·`R3_START_TIME_ERRATA`·`R4_N06_COUNTEREXAMPLE_FIELD_ERRATA`)
5. `bridge-01-r6/bridge_phase_evidence.py` · `bridge-01-r6/bridge_approval.py` — R6-C `STAGE_TIME_RELATION_CONTRACT`·`tie_break_policy`(`canonical_event_sequence_source=VERIFIED_STAGE_EVENTS_ARRAY_POSITION`, `explicit_seq_field_policy=OPTIONAL_AUXILIARY_IF_PRESENT_MUST_EQUAL_ARRAY_POSITION`, `explicit_seq_field_required=false`)·`verify_chain` 명시 `seq` 정수·위치 일치 검사·`sequence_source` 기록
6. `bridge-01-r6/bridge_ledger.py` · `bridge-01-r6/bridge_pipeline.py` — R6-B `recover()` 부재↔내용 불일치 전파(`RECORD_ABSENT`·`RECORD_CONTENT_MISMATCH`·사유/검사/후속조치)·`evaluate_final_acceptance_post_state()`·`POST_COMMIT_REREAD_MISMATCH`/`RECORD_ABSENT`/`UNCONFIRMED`·fault 2종
7. `bridge-01-r6/bridge_boundary.py` · `bridge-01-r6/bridge_dependency_manifest.py` · `bridge-01-r6/execution-input-manifest.json` — R6 경로·보호 목록(765), R6 의존성 매니페스트(schema `reb.r6.execution-input-manifest.1`, AST closure 9 + 명시 비-AST 3 = 관리 12파일 / 478,152B, CB-FINAL 3집합, `r3_dependency_relationship`의 R6 관계)
8. `bridge-01-r6/capture_r6_preservation_snapshot.py` · `bridge-01-r6/compare_r6_preservation.py` · `bridge-01-r6/post_validate_r6.py` · `bridge-01-r6/preservation-before.json` · `bridge-01-r6/preservation-after.json` · `bridge-01-r6/preservation-comparison.json` · `bridge-01-r6/post-validation.json` — 765 스냅샷·시험 구간 전후 대조·별도 단계 최종 765 사후 대조
9. `bridge-01-r6/reproduce_r6_prefix_counterexamples.py` · `bridge-01-r6/run_bridge_r6_tests.py` · `bridge-01-r6/emit_synthetic_trial_artifact.py` · `bridge-01-r6/build_execution_dependency_manifest.py` · `bridge-01-r6/finalize_r6_validation.py` · `bridge-01-r6/final-validation.json` · `bridge-01-r6/SHA256SUMS.txt` — 교정 전 반례 재현기·221 시험 실행기·산출물 빌더·최종 검증·원본 체크섬(34/34 OK)
10. `bridge-01-r6/bridge_command_pins.py` · `bridge-01-r6/bridge_evidence.py` · `bridge-01-r6/bridge_manifest_verify.py` · `bridge-01-r6/bridge_precheck_guard.py` · `bridge-01-r6/bridge_supervisor.py` · `bridge-01-r6/bridge_test_child.py` — R1/R2/R4 코드 유지(6파일, 회귀 기준·무변경; `bridge_test_child.py`는 경로·설명 문자열만 R6 갱신)

> 참고: R5 기준선 37파일은 직전 게시물 `iaas-bridge-01-r5-pilot-015/`(커밋 `b7bcbc0f35e047aa045d16ffeb8e8bb48d13fdfb`)의 `bridge-01-r5/`에, R4 기준선 35파일은 `iaas-bridge-01-r4-pilot-014/`(커밋 `a5ca83bafc0114a5dc1514fa08c642cdf176cada`)의 `bridge-01-r4/`에, R3 기준선 35파일은 `iaas-bridge-01-r3-pilot-013/`(커밋 `168c6ab607967c41d6028732e1d30f0ca11fcf72`)의 `bridge-01-r3/`에, R2 기준선 32파일은 `iaas-bridge-01-r2-pilot-012/`(커밋 `344143b46c63f3def206c5ed190008d0cd5a9b26`)의 `bridge-01-r2/`에, R1 기준선 28파일은 `iaas-bridge-01-r1-pilot-011/`(커밋 `16bcc23daa001e413aee335889c8159c67b05054`)의 `bridge-01-r1/`에 원본 그대로 공개되어 있습니다(raw URL 템플릿 `https://raw.githubusercontent.com/rhk103/DART-/<해당 커밋>/<폴더>/bridge-01-r{k}/<경로>`). 원본 `IAAS-REAL-EXECUTION-BRIDGE-01`(21파일)은 공개 게시되어 있지 않으며 초기 검토는 첨부 번들로 제출됐습니다. R6 폴더에는 R6 산출물 35파일만 있습니다. 이전 `iaas-*` 폴더는 무수정 보존입니다.

## 2. 재검토 체크리스트 (`IAAS-REAL-EXECUTION-BRIDGE-01-R6`)

아래 각 지적에 대해 **R6 교정이 결함 원인을 실제로 제거했는지**를 원문 코드·JSON·문서 기준으로 독립 확인해 주세요. 각 항목 판정은 `CLOSED` / `PARTIAL` / `OPEN` / `NOT_VERIFIED` 중 하나로 주세요.

### 2.1 Handover v14.5 신규 결함·관찰 5건 해소 확인 (`REB6-N01`·`REB6-N03` High · `REB6-N02`·`REB6-N04` Medium · `REB6-OBS-01` Low)

| ID | 심각도 | v14.5 지적(요지) | R6 교정 위치 | 확인 포인트 (시험) |
|---|---|---|---|---|
| **REB6-N01** | High | 명시 교체에서 호출자가 제공한 일반 `(dev, ino)` 객체 식별정보를 해당 작업의 소유권 증거로 사용할 수 있다(`CALLER_SUPPLIED_OWNED_IDENTITY`). OUT-14에도 가드 생성 기록과 별개의 파일에 대해 현재 객체 식별값을 근거로 교체를 허용하는 긍정 기대값이 존재한다. 변경 권한은 신뢰 가능한 작업 생성 기록에 결합하고 일반 객체 식별정보는 보조 대조값으로만 사용해야 한다 | R6-A · `bridge_output_guard.py` | 가드 독립 레지스트리 `_OWNED_FILE_IDENTITIES` — 배타 생성 성공 직후에만 `(path, dev, ino, work_unit_id)`·`recorded_epoch`·`source=GUARD_EXCLUSIVE_CREATE_WORK_UNIT_REGISTRY` 기록(`work_unit_id` 기본 `IAAS-REAL-EXECUTION-BRIDGE-01-R6`). `guarded_replace_text()`는 레지스트리 항목 없으면 `WRITE_REPLACE_OWNERSHIP_UNCONFIRMED`, 다른/이전 작업 단위면 `WRITE_REPLACE_OWNERSHIP_OTHER_WORK_UNIT`, `(dev, ino)` 불일치면 `WRITE_REPLACE_OWNERSHIP_MISMATCH`로 **open/ftruncate 전 거부**, open 후 열린 객체 신원 재대조(`WRITE_REPLACE_OWNERSHIP_MISMATCH_AFTER_OPEN`). 호출자 `owned_identity`는 소유권 증명에서 **완전 제외**(`caller_identity_role=AUXILIARY_ONLY_NOT_OWNERSHIP`, `ownership_source=GUARD_WORK_UNIT_OWNERSHIP_REGISTRY`; 레지스트리 일치 후 보조 기대값으로만 대조, 불일치 거부). `REPLACE_OWNERSHIP_POLICY`(`ownership_registry_key=(path, dev, ino, work_unit_id)`, `caller_supplied_identity=NEVER_OWNERSHIP_EVIDENCE; AUXILIARY_EXPECTATION_ONLY`). **OUT-14 기대값 재검토**: R5 긍정 기대 → R6 거부(`caller_identity_alone_refused`=레지스트리 부재 시 `WRITE_REPLACE_OWNERSHIP_UNCONFIRMED`)로 같은 ID 안에서 변경·명시. 시험 R6-OWN-01~05 · OUT-14 |
| **REB6-N02** | Medium | 실패 정리에서 생성 FD를 닫은 후 `lstat(path)`로 현재 경로가 일반 파일이고 `(dev, ino)`가 열린 객체와 맞는지 확인한 뒤 별도 `os.unlink(path)`를 호출한다. 마지막 객체 확인과 실제 삭제 사이의 일체성이 보장되지 않는다(lstat 후 unlink 전 경로 스왑 시 다른 객체를 삭제할 수 있음). 배타적 변경이 확인되지 않는 영역은 자동 정리보다 불완전 산출물 보존과 잔존 보고를 우선해야 한다 | R6-A · `bridge_output_guard.py` | `_open_parent_dirfd(parent)` — `O_RDONLY\|O_DIRECTORY\|O_NOFOLLOW`로 부모 디렉터리 객체 고정. `_cleanup_created_file` — ① dirfd 기준 `stat(name, dir_fd, follow_symlinks=False)`로 심볼릭/비정규/신원 확인 → ② `open(name, O_RDONLY\|O_NOFOLLOW, dir_fd)` 재오픈 fd의 `fstat` 신원을 생성 신원과 대조(`recheck_opened_fd_verified`) → ③ 같은 dirfd 안 고유 격리명(`.iaas-r6-cleanup-<pid>-<rand>.tmp`)으로 `rename(src_dir_fd, dst_dir_fd)` → ④ 격리명 `O_NOFOLLOW` 재오픈·fd 신원 재대조(`quarantine_fd_verified`) → ⑤ 일치할 때만 `unlink(qname, dir_fd=dirfd)`(unlinkat) 후 보유 fd `st_nlink` 감소·원경로 부재 확인. 격리 후 신원 불일치 시 **삭제 금지·원경로 복원·보존**(`PRESERVED_OBJECT_IDENTITY_MISMATCH_AT_QUARANTINE`, `quarantine_restored=true`, `removed=false`, `residual_preserved=true`), dirfd/재검증/격리/unlinkat 불가 시 삭제 포기·잔존 보존·보고. `FILE_OBJECT_CLEANUP_POLICY`(`unlink_mechanism=DIRFD_O_NOFOLLOW_RECHECK + SAME_DIRFD_QUARANTINE_FD_VERIFY + UNLINKAT_DIR_FD`, `dirfd_or_recheck_unavailable=PRESERVE_AND_REPORT_RESIDUAL`, `residue_zero_prioritized_over_safety=false`). OUT-11~13 의미 유지(OUT-12 정상 자기 객체 정리에 `cleanup_mechanism`·`dirfd_opened`·`quarantine_fd_verified` 추가). 시험 R6-CLN-01~03 · OUT-11~13 |
| **REB6-N03** | High | `final_acceptance_state`가 `confirmed=false`와 내용 불일치 사유를 정상 반환해도 `bridge_pipeline` 사후 조회 분기는 예외가 없으면 `POST_COMMIT_REREAD_VERIFIED`와 재검증 성공을 설정하고 최종 수용 성공을 반환할 수 있다. commit 성공, 재조회 가능, 내용 검증 성공 및 현재 감사 수용을 구분하며 명시적 내용 불일치를 성공으로 승격하지 않아야 한다 | R6-B · `bridge_pipeline.py` | `evaluate_final_acceptance_post_state(post_fa_state)` — `verified = confirmed is True AND checks 비어있지 않고 전건 True AND 필수 4검사 존재 AND mismatch_reasons 공백`; `checks_failed`·`checks_missing`·`record_present`·`reason`·`mismatch_reasons` 보존. 파이프라인 사후 블록(9e)이 조회 성공 여부와 무관하게 이 평가 적용: 통과 → `POST_COMMIT_REREAD_VERIFIED`·`final_acceptance_post_commit_reread_verified=true`·`final_acceptance_content_verified=true`·`final_acceptance_confirmed=true`; 조회 성공·내용 불일치/검사 실패 → `POST_COMMIT_REREAD_MISMATCH`(부재면 `POST_COMMIT_REREAD_RECORD_ABSENT`), `..._reread_verified=false`·`..._content_verified=false`·`..._confirmed=false`·`final_acceptance_requires_independent_reverification=true`·`blocking_reasons=[FINAL_ACCEPTANCE_POST_COMMIT_REREAD_CONTENT_MISMATCH]`(commit 사실·확정 기록 생성은 보존); 조회 예외 → `POST_COMMIT_REREAD_UNCONFIRMED`·commit 보존·현재 수용 미승격. fault `FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_STATE_MISMATCH`·`FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_CHECKS_FALSE`. **FT-14 기대값 재검토**: 사후 조회 예외 케이스 `final_acceptance_confirmed` true→**false**(commit·기록 true 보존), `content_verified=false`·독립 재검증 요구·재실행/승인 재사용 금지 확인 추가, 같은 ID에 내용 불일치·검사 실패 하위 사례 추가. 시험 R6-FA-01~05 · FT-14 |
| **REB6-N04** | Medium | `recover`는 `COMPLETED`의 최종 수용 검증 실패 시 실제 확정 행이 존재하나 내용이 불일치인 경우도 `final_acceptance_record_present=false` 및 기록 부재 사유(`FINAL_ACCEPTANCE_CONFIRMED_RECORD_ABSENT`)로 반환한다. 완료 수용 거부와 재실행 금지는 유지하되 실제 기록 존재, 검증 사유 및 상세 불일치 정보를 그대로 전달해야 한다 | R6-B · `bridge_ledger.py` | `recover()` `COMPLETED` 분기가 `final_acceptance_state()` 반환을 그대로 사용: 기록 부재 → action `COMPLETED_FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION`·`record_present=false`·`reason_code=FINAL_ACCEPTANCE_CONFIRMED_RECORD_ABSENT`·`reason_class=RECORD_ABSENT`·`operator_followup=INDEPENDENT_RECORD_ABSENCE_CONFIRMATION_REQUIRED`·`mismatch_reasons=[]`; 기록 존재·내용 불일치 → action `COMPLETED_FINAL_ACCEPTANCE_CONTENT_MISMATCH_REQUIRES_INDEPENDENT_REVERIFICATION`·`record_present=true`·`final_acceptance_record_present_observed=true`·`final_acceptance_state_reason`·`final_acceptance_mismatch_reasons`(원장 실제 목록)·`final_acceptance_checks`(원장 실제 검사)·`final_acceptance_record`·`reason_code=FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH`·`reason_class=RECORD_CONTENT_MISMATCH`·`operator_followup=INDEPENDENT_LEDGER_CONTENT_INVESTIGATION_REQUIRED`; 정상 확정 `ALREADY_COMPLETED_REFUSE_RERUN`·`completion_accepted=true` 유지. 두 비정상 모두 `completion_accepted=false`·`final_acceptance_confirmed=false`·`auto_resume_allowed=false`·`auto_rerun_allowed=false`·`approval_reuse_allowed=false`. FT-13 보강. 시험 R6-REC-01~03 · FT-13 |
| REB6-OBS-01 | Low(비차단) | 사건 순번 증명은 검증된 사건 배열 위치를 사용하고 명시 `seq` 필드는 존재할 때 위치 일치를 확인한다. 배열 위치를 정식 순번으로 정의하는지 명시 `seq` 자체도 필수인지 계약을 명료화하는 것이 좋다 | R6-C · `bridge_phase_evidence.py`, `bridge_approval.py` | `STAGE_TIME_RELATION_CONTRACT`·`tie_break_policy`에 `canonical_event_sequence_source=VERIFIED_STAGE_EVENTS_ARRAY_POSITION`, `explicit_seq_field_policy=OPTIONAL_AUXILIARY_IF_PRESENT_MUST_EQUAL_ARRAY_POSITION`, `explicit_seq_field_required=false`, `tie_break_sequence_definition` 명시. `verify_chain`은 명시 `seq` 존재 시 정수(bool 제외) 및 배열 위치 일치 검사(불일치 `STAGE_EVENT_SEQ_FIELD_MISMATCH`, `order_proven=false`). 동률 증명은 검증된 배열 위치(0-기반)를 정식 순번으로 사용하고 `sequence_source`·`left_explicit_seq_field_present`·`left_explicit_seq` 기록. 시험 R6-SEQ-01 |

### 2.2 R6-A~R6-C 트랙 대응

| 트랙 | 범위 | 구현/교정 파일 | 종료 조건 충족 근거 |
|---|---|---|---|
| R6-A | 교체 소유권 레지스트리·실패 정리 dirfd/격리 일체성 (`REB6-N01`·`REB6-N02`) | `bridge_output_guard.py`, `bridge_boundary.py` | `_OWNED_FILE_IDENTITIES` `(path, dev, ino, work_unit_id)` 레지스트리·`guarded_replace_text` 레지스트리 전용 게이트·호출자 식별값 보조 전용·`REPLACE_OWNERSHIP_POLICY`·`_open_parent_dirfd`·`_cleanup_created_file` dirfd `O_NOFOLLOW`→격리→fd 재검증→`unlinkat`·`FILE_OBJECT_CLEANUP_POLICY`·보호 목록 765, R6-OWN-01~05·R6-CLN-01~03 |
| R6-B | 사후 재조회 내용 검증 분리·회복 사유 전파 (`REB6-N03`·`REB6-N04`) | `bridge_pipeline.py`, `bridge_ledger.py` | `evaluate_final_acceptance_post_state()`·`POST_COMMIT_REREAD_MISMATCH`/`RECORD_ABSENT`/`UNCONFIRMED`·commit 사실 보존·fault 2종·`recover()` `RECORD_ABSENT` vs `RECORD_CONTENT_MISMATCH` 전파·후속 조치 분리, R6-FA-01~05·R6-REC-01~03 |
| R6-C | 사건 순번 계약 명료화 (`REB6-OBS-01`) | `bridge_phase_evidence.py`, `bridge_approval.py` | `canonical_event_sequence_source`·`explicit_seq_field_policy`·`explicit_seq_field_required=false`·`verify_chain` seq 정수/위치 일치·`sequence_source` 기록, R6-SEQ-01 |

### 2.3 교정 전(pre-fix) 반례 재현 확인 (`pre-fix-counterexamples-r6.json`)

R5 기준선 `/workspace/downloads/iaas-real-execution-bridge-01-r5/`(37파일, `SHA256SUMS.txt` **36/36 일치**·sha256 `69b562599016c3fcd953d9b69a24a7a6f601d5fcda593ecdb896d94427edb7dd`·읽기 전용 import/열람, 1바이트도 변경 없음)와 R4 기준선(`34/34 일치`), R3 기준선(`34/34 일치`), R2 기준선(`31/31 일치`), R1 기준선(`27/27 일치`)에서 **5건 전부 재현**(`counterexample_count=5`, `defect_reproduced_count=5`, `all_defects_reproduced=true`, `r5_originals_untouched=true`, `prefix_temp_root_residue=0`, `generated_at_kst=2026-12-30T19:13:19+09:00`):

| ID | 심각도 | 관측값(R5 코드·산출물) |
|---|---|---|
| **REB6-N01** | High | 가드 생성 기록이 없는 기존 일반 파일을 호출자 supplied `(dev, ino)` 토큰만으로 `TOK1`→`TOK2` 교체 성공(`r5_replace_succeeded=true`, `r5_ownership_source=CALLER_SUPPLIED_OWNED_IDENTITY`, `r5_same_inode_modified_in_place=true`, `r5_guard_has_work_unit_registry=false`) |
| **REB6-N02** | Medium | R5 정리 `lstat` 일치 후 unlink 단계에서 경로를 다른 객체로 바꾸면 R5가 `REMOVED_OWN_CREATED_OBJECT`로 보고하며 다른 객체 삭제(`r5_foreign_object_still_present_after_cleanup=false`, `r5_cleanup_residual_preserved=false`), dirfd·quarantine 미사용(`r5_cleanup_uses_dirfd_no_follow_or_quarantine=false`) |
| **REB6-N03** | High | R5 파이프라인에 사후 재조회 정상 반환 + `confirmed=false` + 내용 불일치(`FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH`)를 주입하면 `r5_completed=true`, `r5_transaction_committed=true`, `r5_post_commit_reread_verified=true`, `r5_post_read_state=POST_COMMIT_REREAD_VERIFIED`, `r5_final_acceptance_confirmed=true` |
| **REB6-N04** | Medium | 샌드박스 확정 행 봉인 해시 변조 후 R5 `final_acceptance_state`는 `record_present=true`·`FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH`, R5 `recover`는 `final_acceptance_record_present=false`·`reason_code=FINAL_ACCEPTANCE_CONFIRMED_RECORD_ABSENT`·`mismatch_reasons=null`·`checks=null`로 반환 |
| **REB6-OBS-01** | Low | 계약 `tie_break_requires_event_seq=true`인데 `stage_events`에서 명시 `seq` 필드를 전부 제거해도 동률이 배열 위치 2<3으로 `ok=true`·`order_proven=true`이고 증명에 `sequence_source` 없음 |

교정 후 동일 입력은 `test-results.json`의 R6-OWN-01~05·R6-CLN-01~03·R6-FA-01~05·R6-REC-01~03·R6-SEQ-01에서 전부 차단·보존·거부·별도 상태로 뒤집힘을 확인해 주세요.

### 2.4 합성 전용 EX-08급 통합 파이프라인 확인 (R6)

단일 흐름: **PRE-A 원문(승인 전) → 승인 원문(PRE-A digest) → 사전검사 → 합성 원장(REQUESTED→VALIDATED→AUTHORIZED→소비→dispatch) → Supervisor gate(PRE_GO_GATES_VERIFIED → SPAWN_GATE_CONFIRMED → GO → mark_running+GO_SENT → 원장 재조회 영속 검증) → 합성 자식 → 결과 캡처 → 증거 생성·디스크 재독해·재검증 → 독립 비교 → 봉인 영수증 → VERIFIED → 최종 사전검증 → COMPLETED → `confirm_final_acceptance()`(FINAL_ACCEPTANCE_CONFIRMED 행+이벤트 단일 트랜잭션) → 사후 재조회(`evaluate_final_acceptance_post_state()` content verified·checks 4/4, `POST_COMMIT_REREAD_VERIFIED`)**.

- `synthetic-pipeline-trial.json`(독립 1회 시험): `execution_id=EXEC-SYNTH-TRIAL-R6`, `approval_record_id=SYNTH-TRIAL-APPROVAL-R6`(합성, 실제 발급 아님), `mode=SYNTHETIC_TEST`, `synthetic_only=true`, `real_execution=false`, `approval_issued=false`, `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `ledger_states=[REQUESTED, VALIDATED, AUTHORIZED, DISPATCH_MARKED, RUNNING, RESULT_CAPTURED, VERIFIED, COMPLETED]`, `pre_completion_verification.confirmed=true`(11/11), `final_acceptance_confirmed=true`, `final_acceptance_confirmation_recorded=true`, `final_acceptance_transaction_committed=true`, `final_acceptance_post_commit_reread_verified=true`, `final_acceptance_content_verified=true`, `final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_post_read_evaluation.verified=true`·`checks_all_true=true`·`required_checks_present=true`·`checks_failed=[]`, `final_acceptance_post_state.confirmed=true`(checks 4/4: `execution_row_binding`, `completion_event_sealed_receipt_recorded`, `sealed_receipt_matches_completion_event`, `confirmation_event_seq_bound`), `ledger_events` 11개(`APPROVAL_CONSUMED`…`EXECUTION_COMPLETED`, **`FINAL_ACCEPTANCE_CONFIRMED`**), `final_acceptance_record`(`confirmation_event_seq=11`, `confirmed_at_utc=2026-12-30T10:13:16.027575Z`), `supervisor_result.go_persistent_verification.ok=true`, `auto_rerun_allowed=false`, `approval_reuse_allowed=false`, 증거 `final_trust_verdict=PASS`, `generated_equals_disk_bytes=true`, `disk_evidence_revalidated=true`, 독립 비교 `all_match=true`; 증거 sha256 `d0be670795a947b5f2c4db574cad97aa6cd07cda69bdb361468b9e124505adff`(11,375B), 결과 sha256 `69b2cd31884e40097178068cc416694bd077bf2e6e1d99882a15534e3f73e50d`(136B), 봉인 영수증 sha256 `ef9aa8e21cb1de35364e42097f7c79b23cafe5272831e57206f33993937dc2d8`, 명령 핀 sha256 `1d10fcd8461dac216504402a96b7b0bc68be6ad8d83baa79e75a9faa7e732369`, 승인 sha256 `1b124ac40b1051f58638e69bd9e24cbf775a25daefa87aa2955c39add61a09a5`, PRE-A 증거 sha256 `62cdedf7a0df937265129bf51983ae56bad341cf150264f2a3faa2274e0a0c0e`.
- R6 교정 경로 확인: 호출자 식별값 단독 교체 거부(R6-OWN-03) / 레지스트리 일치 정상 교체(R6-OWN-01) / 다른 작업 단위 기록 거부(R6-OWN-04) / 격리 중 경로 스왑 탐지·원경로 복원(R6-CLN-02) / dirfd 불가 시 삭제 포기·잔존 보존(R6-CLN-03) / 사후 조회 내용 불일치·검사 실패 승격 금지(R6-FA-03) / 회복 부재↔불일치 구분(R6-REC-01~03) / 명시 `seq` 불일치 체인 거부(R6-SEQ-01).
- `run_real_execution_request()` — `REAL_EXECUTION_LAYER_READY=False` 모듈 상수로 **영구 BLOCKED**, 실제 실행 0(RI-01). 실제 dispatch 허용값 생성 0건.

### 2.5 핵심 검토 항목 10가지 (`focus_reviews`)

회신 JSON의 `focus_reviews` 객체에 아래 **10개 키**로 각각 `{verdict, summary, evidence_ref}`를 적어 주세요.

| 키 | 검토 대상 | 확인 요청 사항 |
|---|---|---|
| `work_unit_ownership_registry_review` | R6-A · `REB6-N01` | `bridge_output_guard.py` `_OWNED_FILE_IDENTITIES` `(path, dev, ino, work_unit_id)` 기록(배타 생성 성공 직후·`source=GUARD_EXCLUSIVE_CREATE_WORK_UNIT_REGISTRY`)·`guarded_replace_text()` 레지스트리 일치 시에만 교체·호출자 `owned_identity` `AUXILIARY_ONLY_NOT_OWNERSHIP` 보조 전용·`WRITE_REPLACE_OWNERSHIP_UNCONFIRMED`/`_OTHER_WORK_UNIT`/`_MISMATCH`/`_MISMATCH_AFTER_OPEN` open/ftruncate 전 거부·open 후 재대조·`REPLACE_OWNERSHIP_POLICY`·`ownership_source=GUARD_WORK_UNIT_OWNERSHIP_REGISTRY`·R6-OWN-01~05 |
| `cleanup_dirfd_quarantine_integrity_review` | R6-A · `REB6-N02` | `_open_parent_dirfd`(O_RDONLY\|O_DIRECTORY\|O_NOFOLLOW)·`_cleanup_created_file` dirfd 기준 `lstat`→`O_NOFOLLOW` 재오픈 fd `fstat` 신원 대조→같은 dirfd 격리명 `rename`→격리 항목 `O_NOFOLLOW` 재오픈·fd 신원 재증→검증된 항목만 `unlinkat(dir_fd)`·fd `st_nlink` 감소·원경로 부재 확인·격리 후 불일치 시 원경로 복원·보존(`PRESERVED_OBJECT_IDENTITY_MISMATCH_AT_QUARANTINE`, `quarantine_restored=true`)·dirfd/재검증 불가 시 삭제 포기·잔존 보존·`FILE_OBJECT_CLEANUP_POLICY`·`residue_zero_prioritized_over_safety=false`·OUT-11~13·R6-CLN-01~03 |
| `post_commit_reread_content_verification_review` | R6-B · `REB6-N03` | `bridge_pipeline.evaluate_final_acceptance_post_state()`(`confirmed is True` AND `checks` 비어있지 않고 전건 True AND 필수 4검사 존재 AND `mismatch_reasons` 공백)·`POST_COMMIT_REREAD_MISMATCH`/`POST_COMMIT_REREAD_RECORD_ABSENT`/`POST_COMMIT_REREAD_UNCONFIRMED`·`final_acceptance_post_commit_reread_verified=false`·`final_acceptance_content_verified=false`·`final_acceptance_confirmed=false`·`final_acceptance_requires_independent_reverification=true`·commit 사실·확정 기록 생성 보존·fault `FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_STATE_MISMATCH`·`FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_CHECKS_FALSE`·R6-FA-01~05 |
| `recovery_record_absent_vs_content_mismatch_review` | R6-B · `REB6-N04` | `bridge_ledger.recover()` `COMPLETED` 분기 `final_acceptance_state()` 실제 반환 전파·부재(`record_present=false`, `FINAL_ACCEPTANCE_CONFIRMED_RECORD_ABSENT`, `reason_class=RECORD_ABSENT`, `operator_followup=INDEPENDENT_RECORD_ABSENCE_CONFIRMATION_REQUIRED`)↔내용 불일치(`record_present=true`, `FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH`, `reason_class=RECORD_CONTENT_MISMATCH`, `final_acceptance_mismatch_reasons`, `final_acceptance_checks`, `operator_followup=INDEPENDENT_LEDGER_CONTENT_INVESTIGATION_REQUIRED`)·action 분리·정상 확정 `ALREADY_COMPLETED_REFUSE_RERUN` 유지·두 비정상 모두 완료 수용 거부·자동 재실행 금지·승인 재사용 금지·FT-13 보강·R6-REC-01~03 |
| `event_sequence_contract_clarity_review` | R6-C · `REB6-OBS-01` | `STAGE_TIME_RELATION_CONTRACT`·`tie_break_policy`의 `canonical_event_sequence_source=VERIFIED_STAGE_EVENTS_ARRAY_POSITION`·`explicit_seq_field_policy=OPTIONAL_AUXILIARY_IF_PRESENT_MUST_EQUAL_ARRAY_POSITION`·`explicit_seq_field_required=false`·`tie_break_sequence_definition`·`verify_chain` 명시 `seq` 정수(bool 제외)·배열 위치 일치 검사·불일치 `STAGE_EVENT_SEQ_FIELD_MISMATCH`·`order_proven=false`·증명 레코드 `sequence_source`·R6-SEQ-01 |
| `out14_ft14_expectation_revision_review` | R6 · `OUT-14`·`FT-14`(및 `FT-13`·`OUT-15`) | `OUT-14` 긍정 기대(caller identity allowed) → 거부(`WRITE_REPLACE_OWNERSHIP_UNCONFIRMED`·`caller_identity_alone_refused`) 명시 변경·같은 시험 ID 유지·가드 생성 객체 교체 `ownership_source=GUARD_WORK_UNIT_OWNERSHIP_REGISTRY`·보조 토큰 불일치 케이스 추가·`FT-14` 사후 조회 예외 케이스 `final_acceptance_confirmed` true→false·`content_verified=false`·독립 재검증 요구·재실행/승인 재사용 금지·내용 불일치/검사 실패 하위 사례 2종 추가·`FT-13` recover 전파 확인 추가·`OUT-15` R5 기준선 보호(36/36·37파일)·R6 정책 상수 확인 추가·기존 204 ID 전원 보존·보고서 §4.2·`requirements-trace.json` |
| `r5_invariant_retention_review` | R5 계약 유지 | R5 4항목 확정 행 교차검증(`final_acceptance_state()` `checks` 4항목)·승인 연결 5사건 체인(`PRE_A_APPROVAL_LINK` seq 2)·동률 증명(`EQUAL_TIMESTAMP_ORDER_PROVEN_*`)·`recover()`/`verify_integrity()` 동일 판정·`auto_rerun_allowed=false`·`approval_reuse_allowed=false`·영속 GO 검증·`exit 0/2/78` 계약·R4 N06 정오표 R5 기록 유지·R3 시작 시각 정오표 13:01:15→13:01:11 KST 원본 무수정 보존 |
| `synthetic_pipeline_r6_review` | R6 · `RI-01~10` · `synthetic-pipeline-trial.json` | R6 교정 경로 단일 흐름, `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `pre_completion_verification.confirmed=true`(11/11), `final_acceptance_confirmed=true`, `final_acceptance_confirmation_recorded=true`, `final_acceptance_transaction_committed=true`, `final_acceptance_post_commit_reread_verified=true`, `final_acceptance_content_verified=true`, `final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_post_read_evaluation.verified=true`(checks 4/4), `final_acceptance_post_state.confirmed=true`, `ledger_events` 마지막 `FINAL_ACCEPTANCE_CONFIRMED`(seq 11), `final_acceptance_record` 해시 5종 바인딩, `go_persistent_verification.ok=true`, `final_trust_verdict=PASS`, `generated_equals_disk_bytes=true`, `disk_evidence_revalidated=true`, `independent_comparison.all_match=true`, `synthetic_only=true`·`real_execution=false`·`approval_issued=false`, 실제 진입 영구 차단 |
| `preservation_and_incident_record_review` | 765 보존·사고 기록·경계 | `preservation-comparison.json` 관리상 합계 **765엔트리 / 35,766,635B** `changed/missing/added=0/0/0`(기존 598 27,956,627B·R1 28 1,098,989B·R2 32 1,403,369B·R3 35 1,616,811B·R4 35 1,782,078B·R5 37 1,908,761B 각각 identical), 관측 구간 19:09:14~19:13:11 KST(237초), `post-validation.json` 765/765 `0/0/0`(별도 단계 19:09:14~19:13:15 KST), `claim_scope.proven_whole_period_no_change_warranty=false`, `final-validation.json` `all_valid=true`·`issues=[]`, 원본 bridge-01 `SHA256SUMS` 20/20·R1 27/27·R2 31/31·R3 34/34·R4 34/34·R5 36/36, R2 08:49 KST R1 4파일 덮어쓰기 사고 기록 보존(`R2_WRITE_INCIDENT_RECORD`, `original_write_prohibition_complied=false`)·**R3/R4/R5/R6 신규 사고 0건**, `d03_isolated=true`, `/workspace/dart` 무변경, 실제 제품 663건 0회, 추가 비용 `$0`, `approval_issued=false`·`REAL_EXECUTION_LAYER_READY=False`·`PRE_A=NOT_RUN`·`EXECUTION=BLOCKED` |
| `regression_and_trace_consistency_review` | 시험 221·추적·기대값 갱신 | `test-results.json` **221/221 PASS / 0 FAIL**, `legacy_66_ids_preserved=true`·`legacy_102_ids_preserved=true`·`preserved_130_ids_preserved=true`·`preserved_164_ids_preserved=true`·`preserved_190_ids_preserved=true`·`preserved_204_ids_preserved=true`, `registered_ids_match_plan=true`, R6 신규 17(`R6-OWN-01~05`·`R6-CLN-01~03`·`R6-FA-01~05`·`R6-REC-01~03`·`R6-SEQ-01`), 기대값·설명 갱신 내역(`OUT-14`·`FT-14`·`FT-13`·`OUT-15`, `OUT-01`·`TR-04`·`POST-01`·`POST-05`, `RE-05`·`RI-09`·`TR-02` 204→221, `TR-04`·`DEP-02`·`DEP-03` R6 매니페스트 키), `trace-consistency-check.json` `all_consistent=true`·`plan_equals_results=true`·`results_equals_trace=true`·`preserved_204_ids_present=true`·`r6_new_ids_present=true`, `requirements-trace.json` 요구 키 **205개**, 카운터 전부 0·`counter_provenance` 4분류·`audit_measured` |

### 2.6 시험 매트릭스 확인 포인트 (221/221)

- `test-results.json`(schema `reb.r6.test-results.1`): **총 221 / PASS 221 / FAIL 0**, `all_pass=true`, `legacy_66_ids_preserved=true`·`legacy_102_ids_preserved=true`·`preserved_130_ids_preserved=true`·`preserved_164_ids_preserved=true`·`preserved_190_ids_preserved=true`·`preserved_204_ids_preserved=true`, `registered_ids_match_plan=true`, 실행 시각 `2026-12-30T19:12:11~19:13:01+09:00`, `output_root_guard.required_arg="--output-root"`·`guard_runs_before_first_write=true`.
- 레거시 66개 식별자 유지: `A-01~06` 6건 · `B-01~13` 13건 · `C-01~12` 12건 · `D-01~14` 14건 · `F-01~07` 7건 · `G-01~08` 8건 · `R-01~05` 5건 · `Z-01` 1건.
- R1 신규 36개(레거시 102 ID 전원 유지): RE-01~06(6) · RB-01~06(6) · RC-01~06(6) · RF-01~08(8) · RI-01~10(10).
- R2 신규 28개: AP-01~08(8) · SG-01~08(8) · EV-01~08(8) · TR-01~04(4).
- R3 신규 34개: OUT-01~06(6) · PA-01~05(5) · TS-01~03(3) · GO-01~05(5) · FT-01~06(6) · REC-01~04(4) · DEP-01~03(3) · POST-01~02(2).
- R4 신규 26개(기존 164 ID 전원 보존): PA-06~10(5) · TS-04~06(3) · FT-07~12(6) · CF-01~04(4) · AR-01~03(3) · OUT-07~10(4) · POST-03(1).
- R5 신규 14개(기존 190 ID 전원 보존): OUT-11~15(5) · TS-07~10(4) · FT-13~15(3) · POST-04~05(2).
- **R6 신규 17개**(기존 204 ID 전원 보존): `R6-OWN-01~05`(5) · `R6-CLN-01~03`(3) · `R6-FA-01~05`(5) · `R6-REC-01~03`(3) · `R6-SEQ-01`(1).
- 기존 204개 ID 중 기대값·픽스처·설명을 갱신한 시험(보고, **의미 있는 기대값 변경 4건 + 설명·계획 수치 갱신**): ① `OUT-14` — 호출자 supplied 일치 `(dev, ino)` 토큰 교체 허용(R5) → 거부(R6, 레지스트리 부재 `WRITE_REPLACE_OWNERSHIP_UNCONFIRMED`), 가드 생성 객체 교체 `ownership_source=GUARD_WORK_UNIT_OWNERSHIP_REGISTRY`, 보조 토큰 불일치 케이스 추가. ② `FT-14` — 사후 조회 예외 케이스 `final_acceptance_confirmed` true→false, `final_acceptance_content_verified=false`·독립 재검증 요구·재실행/승인 재사용 금지 확인 추가, 내용 불일치·검사 실패 하위 사례 2종 추가. ③ `FT-13` — 변조 확정 행 recover 전파 확인 추가. ④ `OUT-15` — R5 기준선 보호(dir/tmp/write-target 거부, SHA 36/36, 37파일)·R6 정책 상수 추가. ⑤ `OUT-01`·`TR-04`·`POST-01`·`POST-05` 설명 R6·765·221 기준 갱신. ⑥ `RE-05`·`RI-09`·`TR-02`·`POST-05` 계획/결과/추적 총수 204→221·보존 204 추가. ⑦ `TR-04`·`DEP-02`·`DEP-03` 의존성 매니페스트 키 `r6_execution_dependency_set`·`r5_12_vs_r6_12` 관계 필드. (`POST-04` R4 N06 정오표 검증은 R5 산출물 기준선으로 동일 유지, R4 원본 무수정.) 레거시 ID·의미는 보존.
- 시험 카운터: `real_approval_issued=0`, `real_product_execution_count=0`, `real_pre_a_measurement_count=0`, `l3_applied_count=0`, `original_chmod_count=0`, `network_calls=0`, `synthetic_only=true`, `synthetic_temp_root_cleanup_remaining=0`; 각 카운터 출처는 `counter_provenance`(4분류)와 `audit_measured`(`socket_connect_calls=0`, `chmod_calls=0`, `chmod_protected_calls=0`)에 기재.
- `trace-consistency-check.json`: `plan_equals_results=true`, `results_equals_trace=true`, `expected_total=221`, `results_total=221`, `legacy_66_ids_present=true`, `legacy_102_ids_present=true`, `preserved_130_ids_present=true`, `preserved_164_ids_present=true`, `preserved_190_ids_present=true`, `preserved_204_ids_present=true`, `r5_new_ids_present=true`, `r6_new_ids_present=true`, `required_requirement_keys_present=true`, `missing_requirement_keys=[]`, `result_failed_ids=[]`, `all_consistent=true`.
- `requirements-trace.json`: 요구 키 **205개** (`REB6-N01`·`REB6-N02`·`REB6-N03`·`REB6-N04`·`REB6-OBS-01`·`R6-DESCRIPTIONS`·`R6-OWN01~05`·`R6-CLN01~03`·`R6-FA01~05`·`R6-REC01~03`·`R6-SEQ01`·`R5-*`·`REB5-*`·`R4-*`·`REB4-*`·`R3-*`·`REB3-*`·`REB2-*`·`R2-*` 등), 시험 221건 전원 매핑·`all_pass=true`.
- `test-log.txt`: 시험별 PASS/FAIL 로그(27,202B, 222행 — 시작 헤더 1 + 시험 221).

### 2.7 경계·미확인·정직 표기 확인

- `approval_issued: false` / `REAL_EXECUTION_LAYER_READY=False` / `REAL_EXECUTION_LAYER=NOT_READY` / `PRE_A=NOT_RUN` / `EXECUTION=BLOCKED` — 어떤 R6 산출물도 실제 실행 승인이 아님을 확인해 주세요.
- 실제 제품 `663건` = **`NOT_RUN`(0회)**, `ELR1-F07-G1~G5`·`TR-GATE-01~05` = `UNCONFIRMED`(0/5) 상태가 유지되는지 확인해 주세요.
- 운영용 HK 승인 채널 진본성 검증 수단 미연결(`UnconnectedAuthenticityPlugin` 기본 fail-closed) — `ALLOW_REAL_DISPATCH` 생성 0건·`approval_issued=false`가 유지되는지 확인해 주세요.
- `d03_isolated: true`, `d03_mixed: false`, `/workspace/dart` 무변경, 실제 제품 실행 0, 외부 발송·AI 호출 0건, 추가 비용 `$0`.
- **투명 기재 ①(08:49 KST 사고 이력 유지 + R3/R4/R5/R6 신규 사고 0건)**: 2026-12-30 08:49 KST R2 초기 시험 실행기가 R1 폴더 4파일을 덮어쓴 사고를 삭제·축소하지 않고 `bridge_output_guard.R2_WRITE_INCIDENT_RECORD`·R6 보고서 §6·이 요청서에 유지했습니다(`original_write_prohibition_complied=false`·`incident_disclosed=true`·`byte_restore_reported=true`). R1 복원 후 `SHA256SUMS` 27/27 OK, R2 `31/31 OK`, R3 `34/34 OK`, R4 `34/34 OK`, R5 `36/36 OK`, R1·R2·R3·R4·R5·기존 598 모두 전후 동일입니다. **R3·R4·R5·R6 작업 중 보호 대상 쓰기는 0건**(`changed/missing/added=0/0/0`)이며, 가드 시험은 임시 더미 디렉터리와 검사 전용 경로만 사용했습니다(OUT-11~15·R6-CLN-01~03·R6-OWN-05, subprocess rc 78 확인). REB6-N01·N02는 정적 결함이었고 실제 신규 보호 파일 손실은 관측되지 않았습니다.
- **투명 기재 ②(R3 시작 시각 정오표)**: R3 보고서의 시험 시작 시각 13:01:15 KST는 오기이며, 원시 기록(`test-results.json` `started_at_kst` `2026-12-30T13:01:11+09:00`, `test-log.txt` 첫 줄 `13:01:11.408`) 기준 **13:01:11 KST**가 정확합니다(R3 종료 시각 13:02:09 양쪽 일치). R3 원본 파일은 수정하지 않았고 R4·R5·R6에서도 그대로 유지합니다. `bridge_output_guard.R3_START_TIME_ERRATA`·R4 보고서 §8에 정오표로 기록되어 있습니다.
- **투명 기재 ③(R4 N06 계측 필드 정오표)**: R4 `pre-fix-counterexamples-r4.json` 원본은 **수정하지 않았고**(sha256 `e219824b2123d5955f13a9c9031a3c7af455b840221483c1f42c7982aa41606d`, R4 `SHA256SUMS.txt` 핀 일치), R5의 신규 `r4-counterexample-field-errata.json`·`bridge_output_guard.R4_N06_COUNTEREXAMPLE_FIELD_ERRATA`·R5 보고서 §8 기록을 R6에서도 그대로 유지합니다. `POST-04` 시험이 R5 산출물 기준선으로 검증합니다.
- **투명 기재 ④(종료 코드 계약 0/2/78)**: rc 0=OK, rc 2=CLI_USAGE_ERROR(argparse 필수 인자 누락 — 검사·쓰기 전), rc 78=POLICY_DENIED(보호/비허용/위험 대상 — guard 거부)로 의미를 구분해 `EXIT_CODE_CONTRACT`로 문서화되어 있습니다(REB4-OBS-01 유지).
- **투명 기재 ⑤(765 관측 구간)**: `preservation-comparison.json`의 대조는 `19:09:14~19:13:11 KST`(237초) 시험 구간 전후 두 시점 관측이며, `post-validation.json`은 시험 종료 후 별도 단계(`19:09:14~19:13:15 KST`)의 최종 765 사후 대조입니다. 둘 다 `proven_whole_period_no_change_warranty=false` — 전 작업 기간 연속 무변경 보증이 아닙니다. 765엔트리 / 35,766,635B는 중복 미제거 관리 집계(기존 728 = 598 + R1 28 + R2 32 + R3 35 + R4 35, + R5 37)이며 신규 동결 범위 승인이 아닙니다.
- **투명 기재 ⑥(OUT-14·FT-14 기대값 재검토)**: R6는 인계 요구에 따라 `OUT-14`·`FT-14`의 기대값을 의미 있게 변경(`OUT-14` 호출자 식별값 단독 교체 허용→거부, `FT-14` 사후 조회 예외 시 `final_acceptance_confirmed` true→false 및 내용 불일치·검사 실패 하위 사례 추가)하고 `FT-13`·`OUT-15`를 보강했습니다. 같은 시험 ID를 유지했으며 시험 삭제·ID 제거는 없습니다. 보고서 §4.2와 `requirements-trace.json`에 명시했습니다.
- **투명 기재 ⑦(카운터 출처)**: 0 카운터는 일괄 선언값이 아니라 4분류(`MEASURED`/`CODE_PATH_BLOCKED`/`DECLARED`/`UNOBSERVED`)로 출처를 표기했습니다.
- **투명 기재 ⑧(R6 정리 정책)**: R6는 소유권 미확인·불확실 잔존을 자동 삭제하지 않고 보존·보고하는 정책을 유지합니다(`residue_zero_prioritized_over_safety=false`, `FILE_OBJECT_CLEANUP_POLICY`).

## 3. 제출 사실 요약 (검증 대상 진술)

아래 수치는 이번 R6 제출물이 주장하는 값이며, 독립 검토 대상입니다.

- **교정 범위(R6-A~R6-C)**: R6-A 교체 소유권 레지스트리(`REB6-N01`)·실패 정리 dirfd/격리 일체성(`REB6-N02`) / R6-B 사후 재조회 내용 검증 분리(`REB6-N03`)·회복 사유 전파(`REB6-N04`) / R6-C 사건 순번 계약 명료화(`REB6-OBS-01`).
- **교정 전 반례 재현**: **5/5 재현** (`pre-fix-counterexamples-r6.json`, 6,220B; R5 37파일 `SHA256SUMS.txt` 36/36 일치·무변경, R4 34/34, R3 34/34, R2 31/31, R1 27/27 일치, `r5_originals_untouched=true`, `prefix_temp_root_residue=0`).
- **교정 후 전체 시험**: **221/221 PASS · 0 FAIL** (`test-results.json`, 224,608B; `test-log.txt`, 27,202B), 기존 204 ID 전원 보존 + R6 신규 17, 시험 카운터 전부 0(출처 4분류), `synthetic_only=true`.
- **요구 추적**: `requirements-trace.json`(43,992B) 요구 키 205개, 시험 221건 전원 `all_pass=true`; `trace-consistency-check.json`(626B) `all_consistent=true`(계획 221 = 결과 221 = 추적 221, 레거시 102·보존 130·보존 164·보존 190·보존 204 ID 전원, `REB6-*`·`R6-*` 요구 키 전원).
- **합성 통합 파이프라인 1회 시험**: `synthetic-pipeline-trial.json`(46,906B) — `mode=SYNTHETIC_TEST`, `synthetic_only=true`, `real_execution=false`, `approval_issued=false`, `execution_id=EXEC-SYNTH-TRIAL-R6`, `decision=SYNTHETIC_VALIDATION_PASS`, `completed=true`, `final_state=COMPLETED`, `ledger_states=[REQUESTED, VALIDATED, AUTHORIZED, DISPATCH_MARKED, RUNNING, RESULT_CAPTURED, VERIFIED, COMPLETED]`, `pre_completion_verification.confirmed=true`, `final_acceptance_confirmed=true`, `final_acceptance_confirmation_recorded=true`, `final_acceptance_transaction_committed=true`, `final_acceptance_post_commit_reread_verified=true`, `final_acceptance_content_verified=true`, `final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_post_read_evaluation.verified=true`, `final_acceptance_post_state.checks` 4/4, `ledger_events` 11개(마지막 `FINAL_ACCEPTANCE_CONFIRMED`, seq 11), `final_acceptance_record`(증거 sha256 `d0be670795a947b5f2c4db574cad97aa6cd07cda69bdb361468b9e124505adff`, 결과 sha256 `69b2cd31884e40097178068cc416694bd077bf2e6e1d99882a15534e3f73e50d`, 봉인 영수증 sha256 `ef9aa8e21cb1de35364e42097f7c79b23cafe5272831e57206f33993937dc2d8`, 명령 핀 sha256 `1d10fcd8461dac216504402a96b7b0bc68be6ad8d83baa79e75a9faa7e732369`, 승인 sha256 `1b124ac40b1051f58638e69bd9e24cbf775a25daefa87aa2955c39add61a09a5`, `confirmation_event_seq=11`, `confirmed_at_utc=2026-12-30T10:13:16.027575Z`), 증거 `final_trust_verdict=PASS`, `generated_equals_disk_bytes=true`, `disk_evidence_revalidated=true`, 독립 비교 `all_match=true`, 샌드박스 종료 후 삭제.
- **보존 검증(765엔트리)**: `preservation-comparison.json`(10,823B) — 기존 598(27,956,627B) + R1 28(1,098,989B) + R2 32(1,403,369B) + R3 35(1,616,811B) + R4 35(1,782,078B) + R5 37(1,908,761B) = **관리상 합계 765엔트리 / 35,766,635B**(중복 미제거), `total_changed=0`·`total_missing=0`·`total_added=0`·`all_identical=true`; `observation_window` 19:09:14~19:13:11 KST(237초), `claim_scope.proven_whole_period_no_change_warranty=false`; `post-validation.json`(6,268B) 별도 단계 최종 765 사후 대조 `765/765`, `0/0/0`, `all_identical=true`(19:09:14~19:13:15 KST); 원본 bridge-01 `SHA256SUMS.txt` 20/20 OK·파일 수 21 유지, R1 `27/27`·파일 수 28 유지, R2 `31/31`·파일 수 32 유지, R3 `34/34`·파일 수 35 유지, R4 `34/34`·파일 수 35 유지, R5 `36/36`·파일 수 37 유지.
- **출력 루트 강제 가드**: `bridge_output_guard.py`(48,284B) — `--output-root` 필수, 허용 루트 2곳(`/workspace/downloads/iaas-real-execution-bridge-01-r6`, `/workspace/.tmp/iaas_bridge_01_r6`) 외 rc 78 hard-fail, `guarded_create_text()` O_EXCL·`verify_open_file_object()`(dev/ino·`/proc/self/fd`), `_OWNED_FILE_IDENTITIES` 작업 단위 소유권 레지스트리·`guarded_replace_text` 레지스트리 전용 게이트, `_open_parent_dirfd`·`_cleanup_created_file` dirfd `O_NOFOLLOW`→격리→fd 재검증→`unlinkat`, `REPLACE_OWNERSHIP_POLICY`·`FILE_OBJECT_CLEANUP_POLICY`, `EXIT_CODE_CONTRACT`(0/2/78), `R2_WRITE_INCIDENT_RECORD`·`R3_START_TIME_ERRATA`·`R4_N06_COUNTEREXAMPLE_FIELD_ERRATA` 보존.
- **실행 의존성 매니페스트**: `execution-input-manifest.json`(26,331B) — schema `reb.r6.execution-input-manifest.1`, `cb_final_pin_sets` 3집합(`new_frozen_scope_approved=false`), R6 AST import closure 9 + 명시 비-AST 3 = 관리 **12파일 / 478,152B**, `r3_dependency_relationship`(`r5_12_vs_r6_12` 관계 포함), legacy 4집합 참조, 원위치 측정 대상 VERIFICATION_SET 64 / PRE-A 387(21,272,165B) / CB-FINAL `CB_FINAL_TRUST_BASELINE_5`·`CB_FINAL_RUNTIME_MEASURE_5`.
- **최종 검증**: `final-validation.json`(14,581B) — `all_valid=true`, `issues=[]`, 전 파일 UTF-8 텍스트(33파일 2,042,087B — 최종 검증·체크섬 생성 전 기준), 임시 잔존 0, 시험 221/221, 원본 20/20, R1 27/27, R2 31/31, R3 34/34, R4 34/34, R5 36/36, 보존 765 동일.
- **원본 체크섬**: `bridge-01-r6/SHA256SUMS.txt` 34항목 `sha256sum -c` **34/34 OK**, 자기 제외 비순환.
- **경계**: `d03_isolated=true`, `d03_mixed=false`, `/workspace/dart` HEAD 무변경, 실제 제품 663건 0회, 외부 발송·AI 호출 0건, 추가 비용 `$0`.

## 4. 제한·경계

- **승인 발급·승인 주장 금지**: `approval_issued`는 항상 `false`입니다. `00-CASE-MANIFEST.json`의 `approval_issued`도 `false`이며, 이 폴더의 어떤 파일도 실제 실행 승인이 아닙니다.
- **실제 제품 663건(및 일부) 실행 0회**: R6의 모든 시험은 **합성 검증 + 정적 검증**이며 실제 제품 경로·실 사용자 데이터·실 도메인에 접촉하지 않았습니다.
- **실제 실행 경로 영구 차단**: `run_real_execution_request()`는 `REAL_EXECUTION_LAYER_READY=False` 모듈 상수로 `REAL_EXECUTION_LAYER_NOT_READY` 차단합니다. 운영용 HK 승인 채널 진본성 검증 수단은 아직 HK가 지정·연결하지 않았습니다.
- **실제 경로 승인 미완(`PENDING_HK`)**: EXEC-PRE-R1 제안 경로와 브릿지 승인 슬롯 루트는 승인 전이며 아무것도 생성되지 않았습니다.
- **실제 후보 4종의 `BOUNDED_FILE_WRITE` 상한**: HK가 승인 리소스 한도에서 확정해야 하며 현재는 합성 시험 값(64KiB)만 사용했습니다.
- **교정 전 반례 5건과 221개 시험은 제출자(합성·정적) 실행 기록**이며 Astra 독립 재실행 결과가 아닙니다.
- **보존 검증 범위**: 관측 시점(19:09:14~19:13:11 KST 시험 구간 및 19:13:15 KST 별도 사후 대조) 파일별 SHA-256 동일성과 기존 기록 핀 일치이며, 전 작업 기간 연속 무변경 보증은 아닙니다. 765엔트리 / 35,766,635B는 중복 미제거 관리 집계입니다.
- **08:49 KST 사고 기록 보존**: R1 폴더 4파일 덮어쓰기 이력과 즉시 바이트 복원(R1 `SHA256SUMS` 27/27 OK)을 `R2_WRITE_INCIDENT_RECORD`·보고서 §6·매니페스트·이 요청서에 그대로 유지했습니다. R3·R4·R5·R6 신규 사고 0건입니다.
- **R3 시작 시각 정오표**: R3 원본은 수정하지 않았고, R3 보고서 13:01:15 KST는 오기이며 원시 기록 기준 13:01:11 KST가 정확합니다(R4 보고서 §8·`R3_START_TIME_ERRATA`·R5·R6에서 유지).
- **R4 N06 계측 필드 정오표**: R4 원본은 수정하지 않았고, R5 신규 기록 `r4-counterexample-field-errata.json`·상수·보고서 §8을 R6에서도 유지합니다.
- **원본 bridge-01 21파일 참조**: 원본 `IAAS-REAL-EXECUTION-BRIDGE-01` 21파일은 공개 게시되어 있지 않습니다. R5 기준선 37파일은 `iaas-bridge-01-r5-pilot-015/`(커밋 `b7bcbc0f35e047aa045d16ffeb8e8bb48d13fdfb`)에, R4 기준선 35파일은 `iaas-bridge-01-r4-pilot-014/`(커밋 `a5ca83bafc0114a5dc1514fa08c642cdf176cada`)에, R3 기준선 35파일은 `iaas-bridge-01-r3-pilot-013/`(커밋 `168c6ab607967c41d6028732e1d30f0ca11fcf72`)에, R2 기준선 32파일은 `iaas-bridge-01-r2-pilot-012/`(커밋 `344143b46c63f3def206c5ed190008d0cd5a9b26`)에, R1 기준선 28파일은 `iaas-bridge-01-r1-pilot-011/`(커밋 `16bcc23daa001e413aee335889c8159c67b05054`)에 공개되어 있습니다. 원본이 필요하면 `additional_material_requests`로 요청해 주세요.
- **GitHub 본문 접근 차단 시**: 이 문서·보고서 본문을 raw URL로 읽지 못하면 HK가 게시본 38파일 전체를 담은 **단일 원문 번들**(`all38.zip`, 게시 파일과 바이트 동일)로 병행 전달합니다.
- 회신은 hk가 Pickle 채팅에 원문 그대로 붙여넣어 전달합니다. 본문 보고서 + 맨 끝 JSON 블록을 한 덩어리로 그대로 주세요.
- 이 게시물은 **IAAS 전용**입니다(`d03_isolated: true`, `d03_mixed: false`, `D-03` 폴더·파일 무접촉).

---

## 5. 상세 보고서 본문 원문 (`bridge-01-r6/00-BRIDGE-01-R6-REPORT.md` 바이트 그대로)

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

---

## 회신 형식 (요청) — 맨 마지막 요약 JSON 블록

**기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라.**

구체적으로:

1. **본문 = 상세 기술 검토 보고서**: 회신 첫머리부터 사람이 읽는 상세 보고서를 작성해 주세요. ① 전체 판정과 근거, ② 지적 5건(`REB6-N01`·`REB6-N03` High · `REB6-N02`·`REB6-N04` Medium · `REB6-OBS-01` Low) 재판정 표(항목·판정·근거·확인 파일·행·수치), ③ R6-A~R6-C 트랙별 확인 결과, ④ 221개 시험(기존 204 + R6 신규 17 OWN/CLN/FA/REC/SEQ) 재검증 결과(통과 확인·미흡 항목), ⑤ 교정 전 반례 5/5 재현 타당성 확인, ⑥ R6 합성 EX-08급 통합 파이프라인·RI-01~10 검토 결과, ⑦ 10개 핵심 검토 항목(`focus_reviews`)별 검토 결과, ⑧ 보존 765엔트리 `0/0/0`·관측 범위(시험 구간/별도 사후 대조)·08:49 KST 사고 기록 보존 및 R3/R4/R5/R6 신규 사고 0건·R3 시작 시각 정오표(13:01:15→13:01:11 KST)·R4 N06 계측 필드 정오표 유지·종료 코드 계약·`OUT-14`/`FT-14` 기대값 재검토 명시·경계(`d03_isolated`, `/workspace/dart` 무변경, 실제 663건 `NOT_RUN`, `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=False`, `PRE_A=NOT_RUN`, `EXECUTION=BLOCKED`) 확인, ⑨ 원문 코드·JSON 대조 근거(파일:행 인용), ⑩ 잔여·신규 결함 목록(ID·심각도·요약·근거), ⑪ 미확인·경계 표기 검토, ⑫ 권고 조치를 **생략·요약 없이 전부** 적어 주세요. 표·근거 인용·판정 이유를 빠뜨리지 말아 주세요.
2. **맨 마지막 = 기계 검증용 요약 JSON 블록 하나**: 상세 보고서 본문이 끝난 뒤, 문서의 **맨 마지막**에 ```` ```json ... ``` ```` 코드 블록 **하나**를 두고 그 안에 아래 형식의 JSON 객체 **하나**를 넣어 주세요. 이 블록이 Pickle 수신 검증기의 파싱 대상입니다.

요약 JSON 필수 필드 (`IAAS-ASTRA-REPLY-V1`):

- `transport_version`: `"IAAS-ASTRA-REPLY-V1"`
- `case_id`: `"IAAS-BRIDGE-01-R6-PILOT-016"`
- `pilot_id`: `"IAAS-BRIDGE-01-R6-PILOT-016"`
- `work_unit`: `"IAAS-REAL-EXECUTION-BRIDGE-01-R6"`
- `in_reply_to`: `"IAAS-REAL-EXECUTION-BRIDGE-01"`
- `reply_to_message_id`: `"MSG-49e4206ce1ae70e49a49aee10552ef1e"` (`00-CASE-MANIFEST.json`의 `message_id` 값)
- `round`: `7` (BRIDGE-01 스레드 — Handover v14.5 `FAIL` 이후 R6 재검토 라운드)
- `auditor`: `"ASTRA"`
- `manifest_sha256`: `00-CASE-MANIFEST.json` **파일 바이트 그대로**의 SHA-256 (64자리 소문자 hex)
- `verdict`: `"PASS"`(R6 교정이 요구를 충족·결함 해소) / `"FAIL"`(미흡·결함 잔존) / `"BLOCK"`(파일을 읽지 못함 — GitHub 본문 접근 차단 시)
- `rationale`: 전체 판정 이유 1문장 이상
- `finding_reassessment`: **5개 항목** 배열 — `REB6-N01`, `REB6-N02`, `REB6-N03`, `REB6-N04`, `REB6-OBS-01`. 각 원소: `{"id": "REB6-N01", "verdict": "CLOSED|PARTIAL|OPEN|NOT_VERIFIED", "summary": "재판정 요약", "evidence_ref": "확인한 파일·행·수치"}`
- `test_verification`: 객체 하나 — `{"total": 221, "verified_pass": <int>, "verified_fail": <int>, "failed_test_ids": [<실패 시험 id>], "preserved_204_ids_preserved": <bool>, "summary": "...", "evidence_ref": "..."}` (221 시험 재검증 집계)
- `pre_fix_repro_verification`: 객체 하나 — `{"total": 5, "verified_reproduced": <int>, "failed_repro_ids": [<재현 안 된 id>], "summary": "...", "evidence_ref": "..."}` (교정 전 반례 5건 재현 확인)
- `focus_reviews`: 객체 하나에 아래 **10개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}` — 키: `work_unit_ownership_registry_review`, `cleanup_dirfd_quarantine_integrity_review`, `post_commit_reread_content_verification_review`, `recovery_record_absent_vs_content_mismatch_review`, `event_sequence_contract_clarity_review`, `out14_ft14_expectation_revision_review`, `r5_invariant_retention_review`, `synthetic_pipeline_r6_review`, `preservation_and_incident_record_review`, `regression_and_trace_consistency_review`
- `artifacts_verified`: 읽고 확인한 파일의 `{"artifact_id", "sha256"}` 목록 — 값은 `00-CASE-MANIFEST.json`의 `files[]` 사용(예: `REQUEST` = 이 문서, `bridge-01-r6/00-BRIDGE-01-R6-REPORT.md`, `bridge-01-r6/test-results.json`, `bridge-01-r6/bridge_output_guard.py`, `bridge-01-r6/bridge_phase_evidence.py`, `bridge-01-r6/bridge_approval.py`, `bridge-01-r6/bridge_ledger.py`, `bridge-01-r6/bridge_pipeline.py`, `bridge-01-r6/bridge_boundary.py`, `bridge-01-r6/bridge_dependency_manifest.py`, `bridge-01-r6/execution-input-manifest.json`, `bridge-01-r6/pre-fix-counterexamples-r6.json`, `bridge-01-r6/synthetic-pipeline-trial.json`, `bridge-01-r6/preservation-comparison.json`, `bridge-01-r6/post-validation.json` 등). 최소한 `REQUEST`와 `bridge-01-r6/00-BRIDGE-01-R6-REPORT.md`를 포함해 주세요.
- `findings`: 발견 사항 배열 (없으면 `[]`). 각 원소: `{"id", "severity": "Critical|High|Medium|Low|Info", "summary", "evidence_ref"(선택)}`
- `additional_material_requests`: 추가 자료 요청 배열 (없으면 `[]`). 각 원소: `{"request_id", "paths", "reason"}`
- `approval_issued`: **항상 `false`** — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `issued_at_utc`: 회신 시각 UTC (예: `2026-12-30T10:30:00Z`)
- (권장, 선택) `track_review`(R6-A~R6-C), `recommended_disposition`, `verification_scope`, `handover` — 이전 회신과 같은 형식의 참고 블록

요약 JSON 골격(값은 직접 확인해서 채웁니다):

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-BRIDGE-01-R6-PILOT-016",
  "pilot_id": "IAAS-BRIDGE-01-R6-PILOT-016",
  "work_unit": "IAAS-REAL-EXECUTION-BRIDGE-01-R6",
  "in_reply_to": "IAAS-REAL-EXECUTION-BRIDGE-01",
  "reply_to_message_id": "MSG-49e4206ce1ae70e49a49aee10552ef1e",
  "round": 7,
  "auditor": "ASTRA",
  "manifest_sha256": "<00-CASE-MANIFEST.json 바이트의 SHA-256>",
  "verdict": "PASS",
  "rationale": "...",
  "finding_reassessment": [
    {"id": "REB6-N01", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB6-N02", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB6-N03", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB6-N04", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB6-OBS-01", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."}
  ],
  "test_verification": {
    "total": 221,
    "verified_pass": 221,
    "verified_fail": 0,
    "failed_test_ids": [],
    "preserved_204_ids_preserved": true,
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
    "work_unit_ownership_registry_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "cleanup_dirfd_quarantine_integrity_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "post_commit_reread_content_verification_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "recovery_record_absent_vs_content_mismatch_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "event_sequence_contract_clarity_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "out14_ft14_expectation_revision_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "r5_invariant_retention_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "synthetic_pipeline_r6_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "preservation_and_incident_record_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "regression_and_trace_consistency_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  },
  "artifacts_verified": [
    {"artifact_id": "REQUEST", "sha256": "<01-AUDIT-REQUEST.md의 sha256>"},
    {"artifact_id": "bridge-01-r6/00-BRIDGE-01-R6-REPORT.md", "sha256": "<해당 파일 sha256>"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2026-12-30T10:30:00Z"
}
```

> GitHub 본문 접근이 차단되어(`verdict: "BLOCK"`) HK의 단일 원문 번들(`all38.zip` 등) 병행 전달분으로 검토를 진행한 경우에도 같은 형식으로 회신해 주시고, `rationale`에 어떤 경로로 파일을 수신했는지 적어 주세요.
