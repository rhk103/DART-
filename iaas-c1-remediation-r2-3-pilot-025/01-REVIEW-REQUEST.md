# 01 — IAAS C1 상태검증 정정 R2.3 (`IAAS-C1-REMEDIATION-DESIGN-01-R2.3`) 독립 기술 검토 요청서 (`IAAS-C1-REMEDIATION-DESIGN-PILOT-025`)

- 케이스 ID: `IAAS-C1-REMEDIATION-DESIGN-PILOT-025` · 파일럿 ID: `IAAS-C1-REMEDIATION-DESIGN-PILOT-025` · 작업 단위: `IAAS-C1-REMEDIATION-DESIGN-01-R2.3` — **C1 상태검증 정정 R2.3 제한적 정정본(30파일, 843,358 B)** 독립 검토 의견 요청
- 검토 단계: **C1 보완형 설계 스레드(`c1-remediation-design-01`) round 6** — Round 5 최종 판정(`IAAS-C1-REMEDIATION-DESIGN-R2-2-PILOT-024-R5`, `FAIL · RETURN_FOR_NARROW_STATE_SEMANTICS_CORRECTION_R2_3`)에 대한 **R2.3 단일 제한적 상태검증 정정 응답**입니다. `IAAS-BRIDGE-01`(Round 10 `PASS`), `READINESS-01`(종결), `EL-R1`(종결), `D-03`과 별개입니다.
- 직전 제출(부모 IAAS 케이스): `IAAS-C1-REMEDIATION-DESIGN-PILOT-024` — 게시 커밋 **`9ac5245362ec09d0fad278a6a0e15aaa0d070a77`** (`iaas-c1-remediation-r2-2-pilot-024/`, 35파일 = R2.2 산출물 32파일 475,631 B + 제어 3파일) · `message_id` `MSG-a842c2fda556fc9e86166c71ee8013e0` — **무변경, 재게시하지 않음**.
- 손자 부모 참조(그랜드페어런트): `IAAS-C1-REMEDIATION-DESIGN-PILOT-023` — 게시 커밋 **`dd2727a04ec8ebb019f2fa4669d8a769edbb12c8`** (`iaas-c1-remediation-r2-1-pilot-023/`, 34파일 = R2.1 산출물 31파일 397,297 B + 제어 3파일) — **무변경, 재게시하지 않음**.
- 원본 참조(그레이트그랜드페어런트): `IAAS-C1-REMEDIATION-DESIGN-PILOT-022` — 게시 커밋 **`c90dbcafc27fb422e255cb0178a4c62b76d1ba03`** (`iaas-c1-remediation-r2-pilot-022/`, 81파일 = R2 원본 78파일 3,560,817 B + 제어 3파일) — **무변경, 재게시하지 않음**.
- **R2 원본 78파일, R2.1 산출물 31파일, R2.2 산출물 32파일은 이번 게시물에 재게시하지 않습니다(`r2_78_files_republished: false`, `r2_1_31_files_republished: false`, `r2_2_32_files_republished: false`).** R2 원본은 커밋 `c90dbcafc27fb422e255cb0178a4c62b76d1ba03`의 `iaas-c1-remediation-r2-pilot-022/`(R2-A `r2-a-sequence-ledger/` 24 · R2-B `r2-b-auth-binding/` 22 · R2-C `r2-c-manifest-prea/` 32)로, R2.1 유효 정정은 커밋 `dd2727a04ec8ebb019f2fa4669d8a769edbb12c8`의 `iaas-c1-remediation-r2-1-pilot-023/`(R2.1 산출물 31파일 — R2.1 `PATCH-01~07` 적용 뷰의 베이스)로, R2.2 유효 정정은 부모 커밋 `9ac5245362ec09d0fad278a6a0e15aaa0d070a77`의 `iaas-c1-remediation-r2-2-pilot-024/`(R2.2 산출물 32파일 — R2.2 `PATCH-R2-2-01~03` 누적 적용 뷰·R2.3 패치의 베이스)로 그대로 참조합니다.
- 회신 대상: Astra Round 5 보고서(`IAAS-C1-REMEDIATION-DESIGN-R2-2-PILOT-024-R5`, `reply-raw.txt` 2,118줄, 101,651 B, sha256 `fc76774a78245d65ecbdf14f3733cb548943f2852791fb7aafd244cb04cfea8c`, Handover v14.16, 검토 기준 시각 2026-12-31 22:01:55 KST) — 판정 `FAIL`, **Round 4 기존 지적 `C1R21-N01~N04`: CLOSED 2(`C1R21-N02`·`N03`) / PARTIAL 2(`C1R21-N01`·`N04`) / OPEN 0**, **신규 5건 `C1R22-N01~N05` — Critical 0 / High 3 / Medium 2**, `R2.2-MR-01~04` ACCEPTED 1 / PARTIAL 3, 권고 처분 `RETURN_FOR_NARROW_STATE_SEMANTICS_CORRECTION_R2_3` · 권고 다음 작업 단위 `IAAS-C1-REMEDIATION-DESIGN-01-R2.3`, 필수 반례 `R5-CE-01~10`, 자료 요청 `R2.3-MR-01~04`
- 기준선: `IAAS-BRIDGE-01-R8.1-PILOT-019` Round 10 `PASS`(합성·정적, 커밋 `5773d6b64f75a1cf2f495031ee9e2eba99127dab`) · `C1 = PARTIAL` · `C1_CURRENT_STATE = UNCONFIRMED` · `C2`(자택 PC/WSL) 제외(2026-12-29 HK 결정) · `C3` 미검토 · `D-03` 완전 분리
- 최종 승인자: `HK`(단독) · **`approval_issued: false`** · **`REAL_EXECUTION_LAYER_READY=false`** · **`PRE_A=NOT_RUN`** · **`HK_D7=NOT_ISSUED`** · **`EXECUTION=BLOCKED`** · **실제 제품 663건 `NOT_RUN`** · **`d03_isolated: true`** · **`d03_mixed: false`** · **`iaas_only: true`** · **`execution_count: 0`** · **`real_regression_663_executed: 0`** · `additional_charge_ceiling_microusd: 0` · `actual_billing_microusd: null` · **폐쇄 주장 수준: "설계·계약·상태 계산 수준이며 Astra Round 6 독립 검토 전 최종 확정 아님"**
- 생성: 2026-12-31T13:51:01Z · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 중계: `HK`
- `message_id`: `MSG-dc0b450e862f1390257bae4df8ab2a6d` (`00-CASE-MANIFEST.json`의 `message_id`와 동일)
- 이 폴더의 `r2-3-state-evidence-correction/` **30파일**은 `/workspace/downloads/iaas-c1-r2-3-state-evidence-correction-20261231/` 원본 **바이트 그대로**입니다(원본 `SHA256SUMS.txt` 자기 제외 **28/28 OK** — R2-B 체크섬 제외 규칙과 동일하게 `SHA256SUMS.txt`와 검증 후 생성된 `evidence/sha256sums-check.txt`를 제외한 28항목). 상위 `SHA256SUMS.txt`는 32항목 = 제어 2파일 + 원본 30파일, 자기 제외·비순환입니다. 승인 발급은 하지 않으며, **검토 의견만** 회신해 주세요.
- 이 게시물은 **IAAS 전용**입니다(`D-03` 감사 폴더·산출물과 무관·미혼합, `d03_isolated: true`, `d03_mixed: false`).
- 이 폴더를 추가하는 커밋의 부모(git parent)는 **`9ac5245362ec09d0fad278a6a0e15aaa0d070a77`**(현재 `main` HEAD = `IAAS Pilot-024` 게시 커밋, `parent_commit`)입니다. 이번 커밋은 새 폴더 `iaas-c1-remediation-r2-3-pilot-025/`만 추가하고 기존 `iaas-*`·`d03-*` 폴더들은 수정·삭제하지 않습니다.
- **링크는 커밋 고정 `raw` URL만 사용합니다**(일반 `github.com` 폴더 화면(`tree`) 링크는 쓰지 않습니다).

## 0. 목적과 회신 요청 (요약)

1. Astra Round 5가 지적한 **신규 5건 `C1R22-N01~N05` (Critical 0 · High 3 · Medium 2)** 을 하나의 R2.3 제한적 상태검증 정정본으로 정리했습니다. Round 5 §17이 요청한 대로 **R2 원본 78파일, R2.1 산출물 31파일, R2.2 산출물 32파일을 반복 제출하지 않고**, 5건과 직접 관련된 R2.3 계약 4종 + 색인(`contracts/`)·누적 패치 1종(`patches/PATCH-R2-3-01.json`)·픽스처 3종(`fixtures/`)·상태 진실표/R5-CE/R4-CE 재검증/회귀 결과(`evidence/`)·통합 검사기(`verify_r2_3_integrated.py`)·유효 산출물 대응표(`02-VALID-ARTIFACT-MAP.md`)만 제출합니다. 변경점과 직접 관련된 반례(`R5-CE-01~10`)와 `R4-CE-01~12` 재검증만 독립 검토해 주세요.
2. **기존 종결 항목은 재개하지 않습니다**: Round 5에서 `CLOSED`로 판정된 `C1R21-N02`, `C1R21-N03`, R2.1 `CLOSED`(`C1R2-N02`·`N04`·`N06`), 이전 `CLOSED` 항목(`C1R1-N02`·`N04`·`N05`·`N06`·`N08`·`N09`, `C1D-N01`·`N04`·`N09`·`N12`·`N14`·`N15`·`N16`·`N17`·`N18`), 그리고 `BRIDGE-01 R8.1`·`READINESS-01`·`EL-R1`은 재개가 필요 없습니다. Round 5에서 `PARTIAL`로 남은 `C1R21-N01`·`C1R21-N04`와 R2.1 `PARTIAL` `C1R2-N01`·`C1R2-N03`·`C1R2-N05`는 이번 신규 5건(`C1R22-N01`·`N02`·`N03`·`N04`·`N05`와 직접 연결)과 직접 관련된 부분만 다루었습니다. Round 5 §17.2의 **변경 금지·유지 사항** — GO 3판정(`CANDIDATE_PRESTART_ALLOWED`·`GO_RELEASE_ALLOWED`·`GO_RECORD_ACCEPTED`) 분리, 후보 1 dispatch 단일화(S09 단일 지점·S10 재평가 금지), GO 사후 8불변조건, 명시적 자격 범위 그룹, S06 소비 → S07 A1 → S08 VM-2 재검증 원칙, 승인 재사용 금지, 미확인 상태 자동 재개 금지, HK 통제 저장소의 기계 쓰기 금지 — 은 **변경하지 않았습니다**(검사 `H-03`, `H-05`, `H-06`).
3. R2.3의 핵심 정정을 중점 확인해 주세요:
   - **`C1R22-N01` (High) — 상태 입력 스키마 선검증 + 효과 기록 3상태**: 원자 술어 계산 전에 `validate_state_input()`이 전체 입력 스키마를 검증한다(필수 top-level 키 `evaluation_point, current_run, context, common_repo, recovery_status, hsa_record, hsa_registry, anchors, effects`, `current_run.run_attempt≥1`, phase별 context 필수 키(S04: `approval_record_id`·`execution_id`·`execution_plan_sha256` / S08: `+ownership_epoch`·`bound_a1_ref`), `common_repo {readable, refs}`, `recovery_status` 허용 값 `{NORMAL, RECOVERY_REQUIRED, ROLLBACK_SUSPECTED}`, 스냅샷 부재 플래그 boolean 강제·`captured_at_utc`, effects 필수 키·boolean 강제). `classify_effects()`는 **PRESENT**(true) / **ABSENT_VERIFIED**(false) / **UNKNOWN**(누락·null·문자열 등 그 외 전부). `REQUIRED_STATE_INPUT_UNKNOWN = len(input_errors)>0` → 최우선 규칙 **`DER-15_R2_3`**(priority 5, `STATE_INPUT_UNKNOWN` / `BLOCKED`). `EFFECT_ABSENT`는 phase 필수 효과 전부 `ABSENT_VERIFIED`일 때만 참(Phase-1 4키: crr·cro·consumption_record·a1 / Phase-2 6키: +eol·dispatch), `FIRST_ENTRY_CONFIRMED`은 입력이 완전할 때만 참, `recovery_status` 누락을 NORMAL로 만들지 않고, `context.bound_a1_ref` 누락은 '비교 생략' 대신 STATE_INPUT_UNKNOWN. 금지 기본값 6종(FD-01~06, 모두 allowed=false). 규칙은 기존 14규칙과 함께 16규칙(priority 순)으로 평가된다.
   - **`C1R22-N02` (High) — S04→S09 연결 합성 경로·소비 상태 보존·전이/부작용 분리**: `effects.consumption_binding {approval_record_id, execution_id, consumption_request_id, a1_anchor_seq, cro_record_sha256}`가 context·A1 앵커(`bound_consumption_request_id`·`bound_approval_record_id`)와 결합 일치하는지 검사(`_binding_match()`). `derive_consumption_state()`는 증거에서만 소비 상태를 계산하며 Phase-2는 `CONSUMED_CONFIRMED` / `CONSUMED_CONFIRMED_BY_ANCHOR` / `UNKNOWN`만 출력(NOT_CONSUMED 계열 미출력, `approval_must_not_become_unconsumed=true`). `DER-16_R2_3`(S08, priority 65): `FIRST_ENTRY_CONFIRMED ∧ EFFECT_ABSENT ∧ NOT_CONSUMPTION_BINDING_CONFIRMED → BLOCKED`(eol_creation_allowed=false); `DER-09_R2_3`(priority 70): `+ CONSUMPTION_BINDING_CONFIRMED → PROCEED_FIRST_PHASE2`. `DISPATCH_ELIGIBLE.all_of`를 16→**17원소**(`CONSUMPTION_CONFIRMED_R2_3` 추가)로 누적 패치(`PATCH-R2-3-01`). 연결 합성 경로 **CP-01~CP-10**(S04_ENTRY → S04_G1a/G1b → 합성 CRR → 합성 소비 확정(CRO·소비 레코드·consumption_binding) → 합성 A1 고정 → S08_ENTRY(DER-09_R2_3) → S08_DISPATCH_ELIGIBILITY(17원소) → 합성 EOL → 합성 후보 1 dispatch → 재진입 검사(DER-12_R2_2 BLOCKED_NO_REENTRY)); 각 단계 `input_state_sha256 == 직전 단계 output_state_sha256`. **합성 상태 전이 횟수**(crr·소비·a1·eol·dispatch 각 1)와 **실제 외부 부작용**(전부 0)을 분리 기록. R4-CE-02 정정 양성(소비 확정 결합 포함)과 R2.2 게시 입력을 음성 대조로 보존(DER-16_R2_3 BLOCKED).
   - **`C1R22-N03` (High) — PRE_FINAL 순번·허용 plan_state·영수증 완전성·overall 전수 확인**: `execution_state_snapshot` 필수 키(plan_state, candidates_verified, termination_mode, terminal_candidates), plan_state 허용 목록 `{COMPLETED, VERIFIED, BLOCKED, EXECUTION_UNCERTAIN}` 외는 `PRE_FINAL_PLAN_STATE_NOT_ALLOWED`; 종결 후보 order 집합(`terminal_candidates`)과 영수증 order 집합 비교 — 누락 `PRE_FINAL_RECEIPTS_INCOMPLETE`, 중복 `PRE_FINAL_RECEIPT_DUPLICATE`, 범위 외 `PRE_FINAL_RECEIPT_OUT_OF_SCOPE`, 같은 order 다른 candidate_id `PRE_FINAL_RECEIPT_CANDIDATE_MISMATCH`, 필수 필드 누락 `PRE_FINAL_RECEIPT_FIELD_MISSING`, 개수 불일치 `PRE_FINAL_SCOPE_INCONSISTENT`; 종결 범위는 `termination_mode`(ALL_COMPLETE / STOP_ON_FIRST_FAILURE) 기준. `anchor_seq == next_seq == len(existing_anchor_kinds)`, `overall = VALID iff seq_check==VALID ∧ payload_check==VALID`, **gate PASS iff seq_check·payload_check·overall 세 값 모두 VALID**. 정정 fixture(`fixture-pre-final-acceptance-r2-3.json`): 기존 앵커 4개 개별 열거, next_seq=4, anchor_seq=4, plan_state=COMPLETED, candidates_verified=4, termination_mode=ALL_COMPLETE, terminal_candidates 1~4, 영수증 1~4 (+양성 변형 3종, 결함 변형 8종). R2.2 원문 fixture는 무변경 음성 대조로 보존(R2.3 seq INVALID·overall INVALID·gate FAIL / R2.2 payload_check VALID 재현).
   - **`C1R22-N04` (Medium) — ES04 존재와 내용 검증 성공 분리**: ES04 항목 `{present, readable, binding_matches, verdict(PASS|FAIL|UNKNOWN), fresh}` → `VERIFIED_PASS` / `ABSENT` / `PRESENT_VERIFICATION_FAILED` / `UNKNOWN`(+ present_state PRESENT/ABSENT/UNKNOWN 분리). `effective_permission_evidence_produced = credential_issued ∧ 전부 present` / `POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED = credential_issued ∧ 전부 VERIFIED_PASS` — 사유 `CREDENTIAL_NOT_ISSUED`, `S04_G1_EVIDENCE_INCOMPLETE`, `S04_G1_VERIFICATION_FAILED`, `S04_G1_VERIFICATION_UNKNOWN`, `OTHER_ATOM_FALSE`. R2.2 형식 불리언 맵은 '존재만 주장'으로 해석(verdict UNKNOWN).
   - **`C1R22-N05` (Medium) — 재열람 `(ledger_instance_id, anchor_seq)` 복합 신원**: 모든 발급·관측 행에 `ledger_instance_id` 필수(누락 `LEDGER_IDENTITY_MISSING`), 발급 목록 전체 단일 원장 강제(혼합 `LEDGER_INSTANCE_MIXED` → seq_check INVALID), `(ledger_instance_id, anchor_seq)` 복합키 색인·대조, 다른 원장 관측은 순번·payload·commit이 같아도 `CROSS_LEDGER_REOBSERVATION_REJECTED`(overall INVALID). 같은 원장 동일 payload·동일 commit은 `REOBSERVATION_OF_EXISTING_ANCHOR`(허용, 신규 발급 0). 기존 `ANCHOR_CONFLICT`·`ANCHOR_REISSUE_CONFLICT` 유지.
4. **누적 적용 순서(명시)**: ① `PILOT-022` 원본(R2 원본 78파일, 커밋 `c90dbcafc27fb422e255cb0178a4c62b76d1ba03` — 무변경 참조) → ② `PILOT-023` 유효 정정(R2.1 `PATCH-01~07` 적용 뷰 31파일, 커밋 `dd2727a04ec8ebb019f2fa4669d8a769edbb12c8` — 무변경 베이스) → ③ `PILOT-024` 유효 정정(R2.2 `PATCH-R2-2-01~03` 누적 적용 뷰 32파일, 커밋 `9ac5245362ec09d0fad278a6a0e15aaa0d070a77` — 무변경 베이스) → ④ **R2.3 추가 정정(`PILOT-025` 게시): `PATCH-R2-3-01`을 ③의 `PATCH-R2-2-02` 누적 적용 뷰 사본(`567f317d8b3a1516ef26cd2feb63458529fd9212cd6164e95fa6fc97800a09f7`, 23,167 B) 위에 누적 적용(완전 교체 아님)** → 적용 뷰 sha256 `be89bf9ef9ce80f306ddda83b4ed22804bd4711265823b926ec44f44a7303fed` / **25,157 B**(`/DISPATCH_ELIGIBLE` 16→17원소, `/atoms`에 `CONSUMPTION_CONFIRMED_R2_3` 추가·`POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED`·`PHASE2_FIRST_ENTRY_CONFIRMED` 정의 보강, `/r2_3_correction` 추가). R2.3 계약 4종이 대응 R2.2 계약의 해당 절을 supersede합니다(`supersedes.r2_2_contract.sha256` 핀 일치 `H-04`). R2.1·R2.2 적용 뷰 10종은 재계산으로 무변경 일치(`A-07`, `A-09`). R2.3 계약이 계승하는 R2.2 계약 유지 절(예: `a2_common_required`, `reason_required_payload.FIRST_DISPATCH_FIXED/CANDIDATE_PROGRESS/RECOVERY_RESOLUTION`, `first_entry_proof`, `s04_g1_evidence_ids`, `s08_required_elements`)과 변경 대상이 아닌 R2.2/R2.1 계약은 그대로 유효합니다.
5. R2.3이 각 신규 결함의 종결 조건을 실제로 충족하는지, 트랙 간 정합성, 연결 합성 경로·상태 의미·적용 뷰의 정합성, 설계에 숨은 전제·신규 결함·회귀 위험이 없는지 **원문 문서·수치·해시 핀 기준으로** 독립 검토해 주세요. 각 결함 `C1R22-N01~C1R22-N05`는 `CLOSED`/`PARTIAL`/`OPEN`/`NOT_VERIFIED` 중 하나로, 추가 자료 요청 `R2.3-MR-01~R2.3-MR-04` 각각은 `ACCEPTED`/`PARTIAL`/`MISSING` 중 하나로 판정해 주세요.
6. **회신 형식**: 기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `round: 6`, `approval_issued: false`)를 붙여 달라. 요약 JSON 블록에는 `finding_disposition_review`(`C1R22-N01~N05` 5키), `r2_3_mr_review`(`R2.3-MR-01~04` 4키), `decision_gate_review`(DG-1~DG-6), `focus_reviews`(12개 핵심 검토 항목)를 포함해 주세요. 전체 형식은 이 문서 맨 끝 **「회신 형식 (요청)」** 절에 있습니다.
7. **GitHub 본문 접근 차단 시**: 이 문서나 하위 폴더 문서를 GitHub raw URL로 읽지 못하는 상황이면(`BLOCK`), HK가 게시본 33파일 전체(원본 30파일 + 제어 3파일)를 별도 원문 묶음으로 전달할 수 있습니다. GitHub 접근이 가능하면 이 문서의 커밋 고정 raw URL을 기준으로 검토해 주세요. R2.2 산출물 32파일은 부모 커밋 `9ac5245362ec09d0fad278a6a0e15aaa0d070a77`의 `iaas-c1-remediation-r2-2-pilot-024/`에서, R2.1 산출물 31파일은 커밋 `dd2727a04ec8ebb019f2fa4669d8a769edbb12c8`의 `iaas-c1-remediation-r2-1-pilot-023/`에서, R2 원본 78파일은 커밋 `c90dbcafc27fb422e255cb0178a4c62b76d1ba03`의 `iaas-c1-remediation-r2-pilot-022/`에서 같은 방식으로 읽을 수 있습니다.

이 요청은 **독립 기술 검토 의견 수집**용입니다. 승인 발급, 실제 제품 663건 실행, 운영 권한 확대, 게이트 상태 승격, 조직·저장소 설정 변경, 신규 자격 발급은 요청 범위가 아닙니다. 이 설계 패키지는 **승인 기록·환경 지정서·실행 권한이 아니며**, 실제 제품 `663건`은 `NOT_RUN`(실행 0회), `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=false`, `PRE_A=NOT_RUN`, `HK_D7=NOT_ISSUED`, `EXECUTION=BLOCKED` 상태를 유지합니다.

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 HK가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다. `00-CASE-MANIFEST.json`의 `files[]`에도 파일별 `raw_url`과 `sha256`이 들어 있습니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-CASE-MANIFEST.json` (매니페스트) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-3-pilot-025/00-CASE-MANIFEST.json` |
| `01-REVIEW-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-3-pilot-025/01-REVIEW-REQUEST.md` |
| `SHA256SUMS.txt` (상위 체크섬, 32항목 = 제어 2 + 원본 30, 자기 제외·비순환) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-3-pilot-025/SHA256SUMS.txt` |

### 1.2 `r2-3-state-evidence-correction/` — R2.3 제한적 상태검증 정정 원본 30파일 (843,358 B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-3-pilot-025/r2-3-state-evidence-correction/<경로>`

| 파일 (`r2-3-state-evidence-correction/<경로>`) | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `00-R2-3-CHANGELOG.md` | 27,021 | `79c1e56a61a064c9f2641ece56aa7300f0b78e58bd6d42ddb208950dd8432465` | R2.3 변경 정본(지적 매핑·정정 요점·적용 순서·산출물·검증 결과·이전 판정 보존·잔여 한계·투명 고지·Pilot-025 게시 참조) |
| `01-FINDINGS-CLOSURE-MATRIX.json` | 22,251 | `7ab2fce816e80bf344f03fceaed95d3d6b9ff16da2b0b58f3dbe27deb35bb09f` | C1R22-N01~N05 폐쇄 매트릭스(변경 파일·라인·검사·반례·음성 대조·잔여 한계·이전 CLOSED 보존) |
| `02-VALID-ARTIFACT-MAP.md` | 5,047 | `e281a07827a37f1535324210b282f21e5af26a79387586db2bd9cd70a4bbd929` | R2.3 유효 검사기·계약·패치·fixture·입력 대응표(sha256 핀 포함), 음성 대조 원문, 재실행 방법 |
| `03-R5-COUNTEREXAMPLES-R2-3.md` | 8,904 | `76f9d0c6a6ca95f92c06cfc7f1ea319ad92fb5ebc843eabcc35e9b176d312a33` | R5-CE-01~10 결과 표 + R4-CE-01~12 재검증 표 + 음성 대조 집계(J-01~J-05) |
| `SHA256SUMS.txt` | 2,922 | `32122be4bb5ec4a6e337714fb6297cd3ac2fed418a4bf001c7325ab7e045e4ad` | R2.3 원본 체크섬 목록 (자기 제외 28항목, 28/28 OK; evidence/sha256sums-check.txt 제외; 원본 그대로) |
| `contracts/c1-r2-3-anchor-prefinal-receipt-ledger-binding-contract.json` | 12,349 | `52dc8bd245859e6b1d58605947b974ad89119ede123362c7ee1da7386fea9c1e` | R2.3 정본 계약 N03·N05 — PRE_FINAL 허용 plan_state·종결 범위 영수증 완전성·overall 전수 gate·재열람 (ledger_instance_id, anchor_seq) 복합 신원 |
| `contracts/c1-r2-3-connected-synthetic-path-contract.json` | 14,581 | `33f83b6f8379eab54b9e86152ba5dd5f939333b459082ef4a8a505a8a6a6e43f` | R2.3 정본 계약 N02 — S04→S09 연결 합성 경로 10단계·합성 전이↔실제 외부 부작용 분리·Phase-2 소비 상태 보존·DISPATCH_ELIGIBLE 17원소 |
| `contracts/c1-r2-3-contract-index.json` | 7,000 | `5eb9733ec99ce107c78e799d4d9fc419dff838096dffe3ffedc92146f5a35e02` | R2.3 계약·패치·fixture·입력 색인 (sha256/bytes, 지적 매핑, R2.3-MR-01~04 매핑, 적용 순서) |
| `contracts/c1-r2-3-es04-verification-state-contract.json` | 7,539 | `299299f219a4fbcc950022ad2756667abc6357a996e843fa14c7d11f5a00dbbe` | R2.3 정본 계약 N04 — ES04 5속성(present·readable·binding_matches·verdict·fresh) 상태 모델, 존재≠검증 |
| `contracts/c1-r2-3-state-input-completeness-contract.json` | 38,061 | `b75c87f3cd26da742dc2140594e0dd7eafab3f67278b42f12e6deae25be988a1` | R2.3 정본 계약 N01 — 상태 입력 스키마 선검증·효과 기록 3상태(PRESENT/ABSENT_VERIFIED/UNKNOWN)·DER-15_R2_3·DER-16_R2_3·DER-09_R2_3·금지 기본값 FD-01~06 |
| `evidence/applied-views-r2-3.json` | 5,735 | `6345a943de4ea5e0ad37a357841464d9d80261581d312072d1c052d269c6cc4e` | R2.1 적용 뷰 7종·R2.2 누적 적용 뷰 3종·R2.3 누적 적용 뷰 1종 해시·바이트 기록 (재계산 대조) |
| `evidence/connected-path-transition-log.json` | 10,642 | `a5003beca6b2c341929ee8b42515e6560efcceaf8dac221241f95c346a80b12b` | S04→S09 연결 합성 경로 CP-01~CP-10 전이 로그(단계별 상태 sha 연결·합성 전이 각 1·실제 외부 부작용 전건 0) |
| `evidence/entry-state-truth-table-r2-3.json` | 12,148 | `96b9ed2fa1386ecb0a759821de359413be7a8d1ee477123a0953b2a6bac2a4a3` | R2.3 상태 진실표 S04 14행 + S08 15행 = 29행(계약 규칙 계산, 29/29 일치) |
| `evidence/preservation-905-recheck.json` | 278 | `dc3a9060cf662ff51c3ca0f66669636b71f6db97fdedcd6c04679cb8b5c6a4d3` | 905 보존 기준선 재해시 결과 (905엔트리/44,750,230 B, changed 0·missing 0·added 0 = 0/0/0) |
| `evidence/r2-1-regression-run.json` | 858 | `38d2f83c9a9264202adaf60f49f9bf13fec81c640bb44c63caae93f6bb4931c3` | R2.1 검사기 임시 사본 재실행 결과 요약(48/48 PASS·음성 대조 9/9·gate PASS, R2.1 원본 무수정) |
| `evidence/r2-2-regression-run.json` | 1,416 | `caad5dc3af78ab9c649af21e28f0c1b0ba49cd31f3c474749c5c5f0eb4efedc2` | R2.2 검사기 임시 사본 재실행 결과 요약(53/53 PASS·음성 대조 9/9·gate PASS, R2.2 원본 무수정) |
| `evidence/r4-ce-01-12-state-evaluation-r2-3.json` | 78,827 | `dba5d2c1d479d33bc1c0fb0ae6e36ccd936e8710d96e3170ee3d95790fb8eef2` | R4-CE-01~12 R2.3 재평가 결과(정상 모델 수락 12/12·결함 모델 거부 12/12·일치 12/12) |
| `evidence/r4-ce-inputs-r2-3.json` | 26,330 | `8340e1a0c989454a7650c79a359a5192597c93bcc8bc16c3658222157a0e7272` | R4-CE 재검증 입력(R4-CE-02 정정 양성·R2.2 음성 대조, R4-CE-05 ES04 상태 객체 양성) |
| `evidence/r5-ce-01-10-state-evaluation.json` | 130,524 | `a72cd4e5cc16fc9af3d4756a8b8efaf3bd70abc6be3cf9eed83d5bc9ddcfe81c` | R5-CE-01~10 상태 계산 결과(정상 모델 수락 10/10·결함 모델 거부 10/10·일치 10/10·합성 전이·외부 부작용 0) |
| `evidence/r5-ce-inputs.json` | 66,226 | `e901f9e93fcf4362c397f8d077dc66a72ac2ea59335eceb3b1f011aa1984a0d2` | R5-CE-01~10 입력 상태·케이스·기대 결과 |
| `evidence/r5-ce-run.log` | 990 | `eccaad5ba99f5960a00544beef67a58f990df2039a52a7600f9282fb6b0b5dd5` | R5-CE-01~10 단독 실행 로그 (SUMMARY total=10 match=10 all_pass=True) |
| `evidence/sha256sums-check.txt` | 1,186 | `2e2dc6bd753e777a5c013b20810aa2491670f3dd9c7ac74f6c723455c15ce6e5` | R2.3 SHA256SUMS 검증 출력 (28/28 OK; 체크섬 대상 제외) |
| `evidence/verification-result.json` | 58,205 | `ab3b247017fc46a97aa097bdf8d7a3e91b7f5a1f5377f3c45ca368f8e4f053d0` | 통합 검사기 실행 결과 — 73검사 73 PASS·양성 68·음성 대조 5/5·연결 경로 도달·진실표 29/29·R5-CE 10/10·R4-CE 12/12 |
| `evidence/verification-run.log` | 13,439 | `f4c06ad774b9dfd02df16777472c3831b766dde9b6e76e82865002f3e28e441a` | 통합 검사기 실행 로그 (73/73 PASS, gate=PASS) |
| `fixtures/fixture-anchor-reobservation-r2-3.json` | 5,222 | `5b61cca1ddc09c8fed590435becf5a39785de9f2aeb91e467d2b193c21a3291a` | 재열람 정정 양성(ledger_instance_id L1) + 결함 변형 6종(교차 원장·충돌·혼합 등) — R5-CE-10 |
| `fixtures/fixture-connected-normal-path.json` | 7,182 | `874421b3b8bbb9e12a11422c045336158f892491952351a8ef846f9ab84a1e77` | 연결 합성 경로 초기 상태·ES04 양성·소비 결합·A1 앵커·Phase-2 atoms·기대 전이 — R5-CE-03·05·06 |
| `fixtures/fixture-pre-final-acceptance-r2-3.json` | 25,543 | `32c694bee07415d2c6b9c1669aed8e8846826e2cb17930e4ca94d0fd75850a82` | PRE_FINAL 정정 양성(기존 앵커 4·next_seq 4·plan_state COMPLETED·영수증 1~4) + 양성 변형 3종 + 결함 변형 8종 — R5-CE-07·08·09 |
| `patches/PATCH-R2-3-01.json` | 16,833 | `3c317db2e17eccda4ca7c0ef19c008f6c19513ab72f89cc34a841400c3084b65` | N02·N04 누적 패치 — eligibility 뷰 DISPATCH_ELIGIBLE 16→17원소·atoms 정의 보강(베이스 R2.2 PATCH-R2-2-02 적용 뷰 567f317d… → 적용 뷰 be89bf9e… 25,157 B) |
| `run_r5_ce_state_evaluation.py` | 1,782 | `6d743d67696632f1088874d65908fffeb691e8b39dc0044f671bbd9fbf5e75bb` | R5-CE-01~10 상태 평가 단독 실행 스크립트 (검사기 상태 평가 함수 재사용, 다른 출력 경로 지원) |
| `verify_r2_3_integrated.py` | 234,317 | `2533fed7cd6c77330bdbbea11f16fa6b7483c53ef8b3eb31b503caf2a51b6123` | R2.3 통합 검사기 (73검사, 양성 68·음성 대조 5, 연결 합성 경로 도달, 상태 진실표 29행, R5-CE 10건, R4-CE 12건 재검증, R2.2/R2.1 회귀) |
| **합계 30파일** | **843,358** | — | 원본 `sha256sum -c` 28/28 OK(자기 제외) |

### 1.3 참조 커밋의 R2.2 32파일 · R2.1 31파일 · R2 원본 78파일 (이 게시물에 재게시하지 않음)

- **R2.2 유효 정정(부모 커밋 `9ac5245362ec09d0fad278a6a0e15aaa0d070a77`, `iaas-c1-remediation-r2-2-pilot-024/r2-2-entry-evidence-correction/` 32파일 / 475,631 B)** — R2.3 패치의 베이스인 R2.2 `PATCH-R2-2-02` 누적 적용 뷰와 R2.2 계약 4종·검사기·R4-CE 반례가 여기에 있습니다. raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/9ac5245362ec09d0fad278a6a0e15aaa0d070a77/iaas-c1-remediation-r2-2-pilot-024/r2-2-entry-evidence-correction/<경로>` (`SHA256SUMS.txt` 30/30 OK)
- **R2.1 유효 정정(커밋 `dd2727a04ec8ebb019f2fa4669d8a769edbb12c8`, `iaas-c1-remediation-r2-1-pilot-023/r2-1-integrated-correction/` 31파일 / 397,297 B)** — R2.1 `PATCH-01~07` 적용 뷰와 R2.1 계약 7종·검사기·반례 15건. raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/dd2727a04ec8ebb019f2fa4669d8a769edbb12c8/iaas-c1-remediation-r2-1-pilot-023/r2-1-integrated-correction/<경로>` (`SHA256SUMS.txt` 29/29 OK)
- **R2 원본(커밋 `c90dbcafc27fb422e255cb0178a4c62b76d1ba03`, `iaas-c1-remediation-r2-pilot-022/`)** — R2-A `r2-a-sequence-ledger/` 24파일 / 887,495 B · R2-B `r2-b-auth-binding/` 22파일 / 910,981 B · R2-C `r2-c-manifest-prea/` 32파일 / 1,762,341 B = **78파일 / 3,560,817 B**, 재해시 78/78 무변경. raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/c90dbcafc27fb422e255cb0178a4c62b76d1ba03/iaas-c1-remediation-r2-pilot-022/<경로>`

### 1.4 먼저 읽을 순서 (권장)

1. `r2-3-state-evidence-correction/00-R2-3-CHANGELOG.md` — R2.3 변경 정본(§1 지적 집계·§2 N01~N05 정정 요점·§3 적용 순서와 적용 뷰·§4 산출물·§5 검증 결과·§6 이전 판정 보존·잔여 한계·투명 고지·§7 Pilot-025 게시 참조)
2. `r2-3-state-evidence-correction/contracts/` 정본 계약 4종(SSOT) — `c1-r2-3-state-input-completeness-contract.json`(N01) · `c1-r2-3-connected-synthetic-path-contract.json`(N02) · `c1-r2-3-anchor-prefinal-receipt-ledger-binding-contract.json`(N03·N05) · `c1-r2-3-es04-verification-state-contract.json`(N04) + `c1-r2-3-contract-index.json`
3. `r2-3-state-evidence-correction/02-VALID-ARTIFACT-MAP.md` — 유효 검사기·계약·패치·fixture·입력 대응표(sha256 핀 포함), 음성 대조로 보존하는 R2.2 원문, 재실행 방법
4. `r2-3-state-evidence-correction/patches/PATCH-R2-3-01.json` — N02·N04 누적 패치(R2.2 PATCH-R2-2-02 적용 뷰 567f317d… → 적용 뷰 be89bf9e… 25,157 B)
5. `r2-3-state-evidence-correction/fixtures/` — `fixture-connected-normal-path.json`(N02 연결 경로) · `fixture-pre-final-acceptance-r2-3.json`(N03 정정 양성+양성 변형 3+결함 변형 8) · `fixture-anchor-reobservation-r2-3.json`(N05 정정 양성+결함 변형 6)
6. `r2-3-state-evidence-correction/03-R5-COUNTEREXAMPLES-R2-3.md` — `R5-CE-01~10` 결과 표 + `R4-CE-01~12` 재검증 표 + 음성 대조 집계
7. `r2-3-state-evidence-correction/01-FINDINGS-CLOSURE-MATRIX.json` — `C1R22-N01~N05` 폐쇄 매트릭스(변경 파일·라인·검사·반례·음성 대조·잔여 한계)
8. `r2-3-state-evidence-correction/verify_r2_3_integrated.py` · `run_r5_ce_state_evaluation.py` · `evidence/verification-result.json` · `evidence/verification-run.log` · `evidence/r5-ce-run.log` — 통합 검사기와 실행 결과(73/73, 음성 대조 5/5)
9. `r2-3-state-evidence-correction/evidence/` — `r5-ce-inputs.json` · `r5-ce-01-10-state-evaluation.json` · `r4-ce-inputs-r2-3.json` · `r4-ce-01-12-state-evaluation-r2-3.json` · `entry-state-truth-table-r2-3.json` · `connected-path-transition-log.json` · `applied-views-r2-3.json` · `r2-2-regression-run.json` · `r2-1-regression-run.json` · `preservation-905-recheck.json` · `sha256sums-check.txt`

## 2. R2.3 보완 요약 — `C1R22-N01~N05` (5/5) 1:1 매핑

### 2.1 `C1R22-N01~N05` 1:1 요약 (상세는 `00-R2-3-CHANGELOG.md`·정본 계약)

| ID | 최종 심각도 | 결함(원문 요약) | R2.3 정정 | 정본 계약·패치·반례 | 검사 |
|---|---|---|---|---|---|
| `C1R22-N01` | **High** | effects 누락을 빈 객체로, 필수 효과값 누락을 false로, recovery_status 누락을 NORMAL로 계산 → 미관측 부재 판정 가능 | 입력 스키마 선검증 `validate_state_input()`, 효과 기록 3상태 PRESENT/ABSENT_VERIFIED/UNKNOWN, `DER-15_R2_3`(priority 5, STATE_INPUT_UNKNOWN BLOCKED), `EFFECT_ABSENT`=전부 ABSENT_VERIFIED, 금지 기본값 FD-01~06, `FIRST_ENTRY_CONFIRMED` 입력 완전 시에만 참 | `contracts/c1-r2-3-state-input-completeness-contract.json` · `verify_r2_3_integrated.py` · `R5-CE-01·02` | `B-01~B-08`, `G-06·G-09` |
| `C1R22-N02` | **High** | 미소비 Phase-2 입력(R4-CE-02)을 정상 EOL·dispatch 도달로 판정, Phase-2 소비 상태 오출력, 합성 전이↔실제 부작용 혼용 | S04→S09 연결 합성 경로 CP-01~CP-10, consumption_binding 결합 검사, 소비 상태 증거만으로 계산(Phase-2는 CONSUMED_CONFIRMED/CONSUMED_CONFIRMED_BY_ANCHOR/UNKNOWN만), `DER-16_R2_3`/`DER-09_R2_3`, `DISPATCH_ELIGIBLE` 17원소, 합성 전이 횟수↔실제 외부 부작용 분리, R4-CE-02 정정 양성+음성 대조 | `contracts/c1-r2-3-connected-synthetic-path-contract.json` · `PATCH-R2-3-01` · `fixtures/fixture-connected-normal-path.json` · `R5-CE-03·05·06` | `C-01~C-10` |
| `C1R22-N03` | **High** | PRE_FINAL 정상 fixture 순번(3≠4)·비허용 plan_state(RESULT_CAPTURED)·영수증 완전성·C-06의 overall 미확인 | 허용 plan_state 4종, 종결 범위 영수증 완전성(누락·중복·범위 외·다른 후보·필드 누락·개수 불일치), `termination_mode` 기준, seq==next_seq==len(existing), overall=seq∧payload, gate는 seq_check·payload_check·overall 세 값 모두 VALID, 정정 fixture(양성+양성 변형 3+결함 변형 8) | `contracts/c1-r2-3-anchor-prefinal-receipt-ledger-binding-contract.json` · `fixtures/fixture-pre-final-acceptance-r2-3.json` · `R5-CE-07·08·09` | `D-01~D-09` |
| `C1R22-N04` | **Medium** | ES04 증거 존재를 내용 검증 성공과 동일시 | ES04 5속성(present·readable·binding_matches·verdict·fresh) 상태 모델, `VERIFIED_PASS`/`ABSENT`/`PRESENT_VERIFICATION_FAILED`/`UNKNOWN`, produced≠verified 분리, `S04_G1_VERIFICATION_FAILED`/`UNKNOWN` 사유 | `contracts/c1-r2-3-es04-verification-state-contract.json` · `verify_r2_3_integrated.py` · `R5-CE-04` | `E-01~E-06` |
| `C1R22-N05` | **Medium** | 앵커 재열람에서 `ledger_instance_id` 결합 미검사 | `ledger_instance_id` 필수(LEDGER_IDENTITY_MISSING), 단일 원장 강제(LEDGER_INSTANCE_MIXED), `(ledger_instance_id, anchor_seq)` 복합키 대조, 교차 원장 `CROSS_LEDGER_REOBSERVATION_REJECTED`, 같은 원장 재열람 허용·신규 발급 0, 기존 충돌 규칙 유지 | `contracts/c1-r2-3-anchor-prefinal-receipt-ledger-binding-contract.json` · `fixtures/fixture-anchor-reobservation-r2-3.json` · `R5-CE-10` | `F-01~F-06` |

### 2.2 추가 자료 요청 `R2.3-MR-01~04` 대응 (Astra Round 5 §17)

| 요청 ID | 요청 자료 | R2.3 산출물 | 상태 |
|---|---|---|---|
| R2.3-MR-01 | 필수 입력의 미생산·null·형식 오류와 실제 부재 확인을 구분하는 상태 입력 스키마 및 fail-closed 판정 자료 (`R5-CE-01~02` 포함) | `contracts/c1-r2-3-state-input-completeness-contract.json`(스키마·3상태·DER-15_R2_3·FD-01~06) · `evidence/r5-ce-inputs.json` R5-CE-01·02 · `evidence/entry-state-truth-table-r2-3.json`(29행) | 포함 |
| R2.3-MR-02 | 동일 승인·실행 문맥의 S04~S09 연결 합성 경로, CRR·소비·CRO·A1·EOL·최초 dispatch 상태 전이, Phase-2 소비 보존, CE-02 미소비 입력의 음성 대조 전환 (`R5-CE-03,05,06` 포함) | `contracts/c1-r2-3-connected-synthetic-path-contract.json` · `patches/PATCH-R2-3-01.json` · `fixtures/fixture-connected-normal-path.json` · `evidence/connected-path-transition-log.json`(CP-01~CP-10, 합성 전이 각 1·실제 부작용 0) · `evidence/r5-ce-inputs.json` R5-CE-03·05·06 | 포함 |
| R2.3-MR-03 | 정상 PRE_FINAL fixture의 실제 순번·허용 상태 정정, seq_check·payload_check·overall 전부 검증, 종결 영수증 집합·원장 신원 결합 (`R5-CE-07~10` 포함) | `contracts/c1-r2-3-anchor-prefinal-receipt-ledger-binding-contract.json` · `fixtures/fixture-pre-final-acceptance-r2-3.json` · `fixtures/fixture-anchor-reobservation-r2-3.json` · `evidence/r5-ce-inputs.json` R5-CE-07~10 | 포함 |
| R2.3-MR-04 | ES04 생산과 검증 성공 분리, 신규 직접 반례 10개와 기존 회귀, 실제 외부 부작용 0과 합성 상태 전이 횟수 구분, 기존 원본을 덮어쓰지 않는 별도 출력 재현 절차 | `verify_r2_3_integrated.py` · `contracts/c1-r2-3-es04-verification-state-contract.json` · `evidence/verification-result.json` · `evidence/r5-ce-01-10-state-evaluation.json` · `evidence/r4-ce-01-12-state-evaluation-r2-3.json` · `evidence/r2-2-regression-run.json` · `evidence/r2-1-regression-run.json` · `02-VALID-ARTIFACT-MAP.md`(재실행 `--out /tmp/...`) · `SHA256SUMS.txt` | 포함 |

### 2.3 누적 적용 순서와 적용 뷰 해시

| R2.3 패치 | 베이스(R2.2 패치·적용 뷰) | 대상 R2 원본 | 지적 | R2.3 적용 뷰 sha256 | R2.3 뷰 B |
|---|---|---|---|---:|---:|
| `PATCH-R2-3-01` | `PATCH-R2-2-02` · `567f317d8b3a1516…` (23,167 B) | `c1-r2a-eligibility-separation-contract.json` | `C1R22-N02`, `C1R22-N04` | `be89bf9ef9ce80f306ddda83b4ed22804bd4711265823b926ec44f44a7303fed` | 25,157 |

- 직전 R2.2 누적 적용 뷰 3종(`PATCH-R2-2-01` `d53c94d01fd9a0f2…` 22,641 B · `PATCH-R2-2-02` `567f317d8b3a1516…` 23,167 B · `PATCH-R2-2-03` `1ec521216f8461fa…` 32,675 B)과 R2.1 적용 뷰 7종(`PATCH-01~07`)은 매 실행 재계산 대조 결과 전건 일치합니다(`evidence/applied-views-r2-3.json`, `A-07`·`A-09`).
- R2.3 계약 4종의 `supersedes.r2_2_contract.sha256`은 실제 R2.2 계약 파일 해시와 일치합니다(`H-04`).

### 2.4 R2.2·R2.1에서 유지되는 것 (변경 0 — Round 5 §17.2)

- GO 3판정 분리(`CANDIDATE_PRESTART_ALLOWED`·`GO_RELEASE_ALLOWED`·`GO_RECORD_ACCEPTED`)와 `GO_INVARIANTS_VERIFIED` 사후 조건화 (`H-03`)
- 후보 1 dispatch 단일화(S09 단일 지점·S10 후보 1 Running부터·재평가 금지) (`H-03`)
- 자격 범위 그룹 4종·HK Reader 2저장소 읽기 구조, S08 시점 통일, `#27`(`NOT_RUN` 유지) (`H-03`, `H-06`)
- `C1R21-N02`·`C1R21-N03` CLOSED 유지(구조 변경 없음, `G-01`), `C1R21-N01`·`C1R21-N04` PARTIAL 유지(미관측 처리·연결 소비 상태 보강), `C1R2-N02`·`N04`·`N06` CLOSED 유지(`H-03`), R2.1 계약 7종 핀(`H-05`)

## 3. R2.3 검증 결과 요약 (작성자 로컬 읽기 전용, 외부 변경 0회)

- **원본 체크섬**: `r2-3-state-evidence-correction/` **30파일 / 843,358 B** 전부 원본 바이트와 동일. 원본 `SHA256SUMS.txt` 자기 제외 **28/28 OK**(제외 규칙: 전체 30파일 − `SHA256SUMS.txt` − 검증 후 생성되는 `evidence/sha256sums-check.txt` = 28); 상위 `SHA256SUMS.txt` **32항목**(제어 2 + 원본 30) 자기 제외, `sha256sum -c` **32/32 OK**.
- **통합 검사기 `verify_r2_3_integrated.py`**: **총 73검사 — 73 PASS / 0 FAIL, 양성 68 · 음성 대조 5/5 검출, gate = PASS**(`evidence/verification-result.json`, 로그 `evidence/verification-run.log`). 그룹별: `A_INPUT_INTEGRITY` 10(R2 원본 78파일 재해시 무변경·R2.1 31파일 핀 일치·R2.2 32파일 무변경·적용 뷰 재계산·905 보존 0/0/0·경계 플래그·민감정보 `PASS_0_HITS`·색인 핀) · `B_N01_UNKNOWN_EVIDENCE` 8 · `C_N02_CONNECTED_PATH` 10 · `D_N03_PREFINAL_RECEIPTS` 9 · `E_N04_ES04_MODEL` 6 · `F_N05_LEDGER_BINDING` 6 · `G_R4_RECHECK` 10 · `H_REGRESSION` 6 · `I_MATRIX_DOC` 3 · `J_NEGATIVE_CONTROL` 5(음성 대조).
- **도달 가능성(정의 변경)**: `NORMAL_PATH_REACHABLE` = **연결 합성 경로 10단계 완주**(S04→S05→S06→S07→S08→S09→후보 1 dispatch)이며 개별 최초성 결과의 논리곱이 아니다. `STATIC_STRUCTURE_CHECKS=PASS` · `NORMAL_PATH_REACHABLE=true` · `R5_CE_ALL_PASS=true` · `R4_CE_ALL_PASS=true` → gate PASS. 합성 상태 전이 `{crr_created:1, approval_consumed:1, a1_fixed:1, eol_created:1, candidate1_dispatched:1}`, 실제 외부 부작용(CRR·소비·EOL·제품 dispatch·자동 재소비·자동 재개) 전건 0.
- **`R5-CE-01~10` 상태 기반 결과**: 정상 모델 수락 **10/10**, 결함 모델 거부 **10/10**, 일치 **10/10** (`evidence/r5-ce-01-10-state-evaluation.json`, `evidence/r5-ce-run.log`, `03-R5-COUNTEREXAMPLES-R2-3.md`). 세부 케이스: R5-CE-01 6 · R5-CE-02 7 · R5-CE-04 7 · R5-CE-06 3 · R5-CE-09 5 · R5-CE-10 2.
- **`R4-CE-01~12` 재검증**: 일치 **12/12**, 정상 수락 12/12, 결함 모델 거부 12/12 (`evidence/r4-ce-01-12-state-evaluation-r2-3.json`). R4-CE-02 R2.2 게시 입력과 R4-CE-05 존재-only 양성은 음성 대조로 이동.
- **상태 진실표**: S04 14행 + S08 15행 = **29행, 29/29 일치**(`evidence/entry-state-truth-table-r2-3.json`).
- **R2.2 회귀**: R2.2 산출물 임시 사본에서 `verify_r2_2_integrated.py` 재실행 → **53/53 PASS, 음성 대조 9/9, gate PASS**(`evidence/r2-2-regression-run.json`). **R2.1 회귀**: 임시 사본 재실행 → **48/48 PASS, 음성 대조 9/9, gate PASS**(`evidence/r2-1-regression-run.json`).
- **R2 원본·R2.1·R2.2 무변경**: R2 원본 78파일 / 3,560,817 B 재해시 78/78 일치(`A-01`); R2.1 31파일 핀 31/31·`SHA256SUMS` 29/29 OK; R2.2 32파일 `SHA256SUMS` 30/30 OK(`A-10`).
- **보존 905 기준선**: **905엔트리 / 44,750,230 B · changed 0 · missing 0 · added 0** = `0/0/0`(`A-03`; `evidence/preservation-905-recheck.json`).
- **민감정보 스캔(작성자 로컬)**: `PASS_0_HITS`(`A-05`); 게시 전 스테이징 사전 스캔도 `PASS_0_HITS`(33파일 / 960,697 B).
- **상태 유지**: `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=false`, `PRE_A=NOT_RUN`, `PRE_A_SATISFIED=0`, `HK_D7=NOT_ISSUED`, `EXECUTION=BLOCKED`, 실제 663건 `NOT_RUN`, `actual_billing_microusd=null`, `additional_charge_ceiling_microusd=0`, `C1=PARTIAL`, `C1_CURRENT_STATE=UNCONFIRMED`.
- **미확인·잔여 위험**: ① R2.3은 **설계·계약·상태 계산 검사만** 했습니다 — 구현 0, 외부 접속 0, 자격 발급 0, 조직·저장소 변경 0, PRE-A 실측 0, 제품 663건 0. ② 연결 경로·소비 결합(`effects.consumption_binding`)·ES04 상태 입력·PRE_FINAL `terminal_candidates`/`candidates_verified`는 합성 스키마이며 실제 원장·환경 레코드와의 매핑은 DG-4 구현 단계 과제입니다. ③ 조직 전체(`iaas-approvals`·`iaas-anchors`·HK 계정) 동시 침해는 범위 밖입니다. ④ 실제 공통 저장소·레지스트리 판독 구현체의 스키마 강제, VM-2 환경 재검증·RV-30 실제 관측은 미수행입니다. ⑤ 첫 재dispatch 보수적 차단 정책·`/workspace/c1/`·`ownership_epoch` 초기 1·후보 잔여 360초는 DG-1 HK 결정 사안 유지, `execution_plan_sha256=null/NOT_COMPUTED` 유지. ⑥ **폐쇄 주장은 설계·계약·상태 계산 수준이며 Astra Round 6 독립 검토 전 최종 확정이 아닙니다**.

## 4. 이 게시물의 경계·투명 고지

- **게시**: HK 승인 **#181355**(2026-12-31 22:15:45 KST 카드 답변 ① "R2.3 단일 통합 정정 바로 착수 (5건 + R5-CE-01~10, 완료 시 Pilot-025 자동 게시)")에 따라 `rhk103/DART-`(감사자료 전용 비공개 저장소)에 새 폴더 `iaas-c1-remediation-r2-3-pilot-025/`만 추가하는 **단일 비강제 fast-forward 커밋**. 부모 커밋(git parent) = `9ac5245362ec09d0fad278a6a0e15aaa0d070a77`(`IAAS Pilot-024` 게시 커밋, 무변경), `parent_iaas_commit` = `9ac5245362ec09d0fad278a6a0e15aaa0d070a77`(`Pilot-024`), `grandparent_reference_commit` = `dd2727a04ec8ebb019f2fa4669d8a769edbb12c8`(`Pilot-023`), R2 원본 참조 = `c90dbcafc27fb422e255cb0178a4c62b76d1ba03`(`Pilot-022`). 기존 폴더 수정·삭제 0, 강제 푸시 0, `D-03` 미혼합, `rhk103/dart` 무접촉.
- **구성**: 제어 3파일(`00-CASE-MANIFEST.json`, `01-REVIEW-REQUEST.md`, `SHA256SUMS.txt`) + 원본 30파일(`r2-3-state-evidence-correction/`) = **33파일 / 960,697 B**. 아카이브(zip 등) 없음.
- **R2 원본 78파일 · R2.1 산출물 31파일 · R2.2 산출물 32파일 미재게시**: `r2_78_files_republished: false`, `r2_1_31_files_republished: false`, `r2_2_32_files_republished: false`. R2 원본 78파일(3,560,817 B)은 커밋 `c90dbcaf…`의 `iaas-c1-remediation-r2-pilot-022/`를, R2.1 산출물 31파일(397,297 B)은 커밋 `dd2727a0…`의 `iaas-c1-remediation-r2-1-pilot-023/`을, R2.2 산출물 32파일(475,631 B)은 부모 커밋 `9ac52453…`의 `iaas-c1-remediation-r2-2-pilot-024/`를 그대로 참조합니다. R2.3 패치는 R2.2 적용 뷰 사본(메모리)에만 누적 적용한 **적용 뷰**와 델타이며 R2 원본·R2.1·R2.2 산출물은 어떤 패치에도 수정되지 않습니다(재해시·핀 일치).

**투명 고지 (HK 결정·제안값·변경점 — 검토 시 판단 근거로 봐 주세요)**

1. **DG-1 대기**: Round 5 판정에서도 DG-1(설계 확정)은 `CONDITIONAL`입니다. HSA 확장 필드(`bound_run_identity`·`start_authorization_seq`·`prestart_common_repo_ref_snapshot`)의 HK dispatch 수동 동작 포함 채택, 첫 재dispatch 보수적 차단 정책, `S04-G1`·#27 해석 분리, 방안 A, `/workspace/c1/` 제어 루트, ALL_445, 읽기·쓰기 자격 분리, 신규 저장소 2개는 모두 **HK 결정 대상**입니다. R2.3은 이들을 채택·승인으로 선언하지 않으며, 정정본 제출 후 **결정 대기** 상태입니다.
2. **제안값 `/workspace/c1/`**: 신규 C1 코드 루트 **`/workspace/c1/`**은 **미승인 제안값**입니다(HK-D2 경로 레이아웃 승인 대상). `ownership_epoch` 초기 1, 후보 잔여 창 360초도 제안값 그대로입니다.
3. **`execution_plan_sha256 = null` / `EXECUTION_PLAN_SHA256_STATUS=NOT_COMPUTED`**: `execution_plan_id`·`execution_id`는 HK-D7 발급 시 HK가 부여하므로 R2.3에서도 임의 값·digest를 만들지 않았습니다. `candidate_roster_sha256`(제출값 `509d10bb…4c56`)도 독립 재산출하지 않았습니다.
4. **HSA 기록의 HK 부담**: 소비 시도 1회당 HSA-P1 1건(확장 필드 `bound_run_identity`·`start_authorization_seq`·prestart 스냅샷 포함), Phase-2 시작 승인 1건(HSA-P2), 앵커 1건당 RSC 스냅샷 — 모두 HK 기존 수동 commit 흐름에 붙습니다.
5. **검증 성격**: R2.3은 설계·계약·상태 계산 검사만 했습니다. 구현 0, 외부 접속 0, 자격 발급 0, 조직·저장소 변경 0, PRE-A 실측 0, 제품 663건 0. 실제 GitHub raw 원문 재접속이나 외부 대조는 하지 않았고 로컬 R2·R2.1·R2.2 원본 폴더(읽기 전용)를 기준으로 했습니다.
6. **원본 고유 인용 유지(투명 고지)**: 동결 원본 `r2-3-state-evidence-correction/`의 내부 `source_round`는 이 정정이 응답하는 직전 회차(Round 5)를 가리키며, `case_id`는 `IAAS-C1-REMEDIATION-DESIGN-PILOT-025`로 게시 폴더와 일치합니다. 원본 안의 `PILOT-024` 언급은 부모 IAAS 케이스 참조입니다.
7. **검사기 동작 중 일시적 접촉 고지**: R2.3 제작 중 R2.2 검사기를 읽기 전용으로 import(결함 재현 음성 대조)하는 과정에서 Python 바이트코드 캐시(`__pycache__`)가 R2.2 폴더에 생겼음을 발견하고 즉시 제거해 R2.2 32파일·`SHA256SUMS` 30/30 원상태를 확인했습니다. R2.3 검사기는 `sys.dont_write_bytecode=True`로 같은 현상을 방지하며 `A-10`이 R2.2 폴더 파일 수(32)와 체크섬을 검사합니다. R2.2 파일 내용은 변경되지 않았습니다.
8. **원본 경로 문자열**: 원본 문서 안의 샌드박스 경로 문자열(`/workspace/...`)은 기존 Pilot-001~024와 동일하게 원본 그대로 게시·고지합니다. 개인정보·시크릿·VM IP·전화·이메일은 0건(`PASS_0_HITS`)입니다.
9. **공개 저장소**: 인터넷 누구나 볼 수 있고 Git 이력은 영구 보존됩니다. **최종 승인권자**: HK 단독. 이 패키지는 승인 기록·환경 지정서·실행 권한이 아니며 어떤 권한도 부여하지 않습니다(`approval_issued=false`).

## 회신 형식 (요청) — 맨 마지막 요약 JSON 블록

**상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `round: 6`, `approval_issued: false`)를 붙여 달라.**

구체적으로:

1. **본문 = 상세 기술 검토 보고서**: 회신 첫머리부터 사람이 읽는 상세 보고서를 작성해 주세요. ① 전체 판정과 근거, ② `C1R22-N01~C1R22-N05` 5건별 R2.3 보완 검토 결과와 근거(문서·행·수치·해시 핀), ③ `R2.3-MR-01~R2.3-MR-04` 각 자료의 확인 결과, ④ `R5-CE-01~10` 상태 계산 결과와 `R4-CE-01~12` 재검증·음성 대조 검토, ⑤ `DG-1~DG-6` 결정 게이트 R2.3 재검토(특히 DG-1 대기·제안값·`execution_plan_sha256=null`), ⑥ 누적 적용 순서(PILOT-022 → PILOT-023 → PILOT-024 → PILOT-025)·적용 뷰 정합성과 R2.2/R2.1 회귀, 신규 결함·잔여 위험·경계 표기 검토, ⑦ 권고 조치(`recommended_disposition`)를 **생략·요약 없이 전부** 적어 주세요.
2. **맨 마지막 = 기계 검증용 요약 JSON 블록 하나**: 상세 보고서 본문이 끝난 뒤, 문서의 **맨 마지막**에 ```` ```json ... ``` ```` 코드 블록 **하나**를 두고 그 안에 아래 형식의 JSON 객체 **하나**를 넣어 주세요.

요약 JSON 필수 필드(`IAAS-ASTRA-REPLY-V1`):

- `transport_version`: `"IAAS-ASTRA-REPLY-V1"`
- `case_id`: `"IAAS-C1-REMEDIATION-DESIGN-PILOT-025"`
- `in_reply_to`: `"IAAS-C1-REMEDIATION-DESIGN-01"` (동일 스레드 원 작업 단위)
- `reply_to_message_id`: `"MSG-dc0b450e862f1390257bae4df8ab2a6d"` (`00-CASE-MANIFEST.json`의 `message_id` 값)
- `round`: `6`
- `auditor`: `"ASTRA"`
- `manifest_sha256`: `00-CASE-MANIFEST.json` **파일 바이트 그대로**의 SHA-256 (64자리 소문자 hex)
- `verdict`: `"PASS"`(R2.3이 요구를 충족하고 중대한 결함 없음) / `"CONDITIONAL"`(조건·수정 권고 있음) / `"FAIL"`(중대 결함·구조 오류로 추가 수정 필요) / `"BLOCK"`(파일을 읽지 못함)
- `rationale`: 전체 판정 이유 1문장 이상
- `finding_disposition_review`: 객체 하나에 `C1R22-N01`~`C1R22-N05` **5개 키**. 각 값: `{"disposition": "CLOSED|PARTIAL|OPEN|NOT_VERIFIED", "summary": "판정 요약", "evidence_ref": "확인한 파일·행·수치"}`
- `r2_3_mr_review`: 객체 하나에 `R2.3-MR-01`~`R2.3-MR-04` **4개 키**. 각 값: `{"disposition": "ACCEPTED|PARTIAL|MISSING", "summary": "...", "evidence_ref": "..."}`
- `decision_gate_review`: 객체 하나에 `DG-1`~`DG-6` **6개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}`
- `focus_reviews`: 객체 하나에 아래 **12개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}` — 키: `c1r22_n01_state_input_completeness_and_unknown_evidence_review`, `c1r22_n02_connected_synthetic_path_and_consumption_preservation_review`, `c1r22_n03_prefinal_receipt_scope_and_plan_state_review`, `c1r22_n04_es04_verification_state_separation_review`, `c1r22_n05_ledger_bound_anchor_reobservation_review`, `r5_ce_01_10_state_evaluation_review`, `r4_ce_01_12_recheck_and_negative_controls_review`, `cumulative_application_order_and_applied_views_review`, `r2_2_and_r2_1_regression_and_closed_preservation_review`, `r2_originals_r2_1_r2_2_non_republished_reference_review`, `preservation_905_and_boundary_review`, `internal_consistency_and_hash_pin_review`
- `artifacts_verified`: 읽고 확인한 파일의 `{"artifact_id", "sha256"}` 목록 — 값은 `00-CASE-MANIFEST.json`의 `files[]` 사용(예: `REQUEST` = 이 문서, `r2-3-state-evidence-correction/00-R2-3-CHANGELOG.md`, `r2-3-state-evidence-correction/contracts/c1-r2-3-state-input-completeness-contract.json` 등). 최소한 `REQUEST`와 R2.3 변경 정본을 포함해 주세요.
- `findings`: 신규로 발견한 사항 배열(없으면 `[]`). 각 원소: `{"id", "severity": "Critical|High|Medium|Low|Info", "summary", "evidence_ref"(선택), "status": "OPEN|CLOSED|PARTIAL|NOT_VERIFIED"}`
- `additional_material_requests`: 추가 자료 요청 배열(없으면 `[]`). 각 원소: `{"request_id", "paths", "reason"}`
- `approval_issued`: **항상 `false`** — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `issued_at_utc`: 회신 시각 UTC (예: `2026-12-31T13:30:00Z`)
- (권장, 선택) `recommended_disposition`, `verification_scope`, `handover`

요약 JSON 골격(값은 직접 확인해서 채웁니다):

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-C1-REMEDIATION-DESIGN-PILOT-025",
  "in_reply_to": "IAAS-C1-REMEDIATION-DESIGN-01",
  "reply_to_message_id": "MSG-dc0b450e862f1390257bae4df8ab2a6d",
  "round": 6,
  "auditor": "ASTRA",
  "manifest_sha256": "<00-CASE-MANIFEST.json 바이트의 SHA-256>",
  "verdict": "CONDITIONAL",
  "rationale": "...",
  "finding_disposition_review": {
    "C1R22-N01": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R22-N02": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R22-N03": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R22-N04": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R22-N05": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."}
  },
  "r2_3_mr_review": {
    "R2.3-MR-01": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "R2.3-MR-02": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "R2.3-MR-03": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "R2.3-MR-04": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."}
  },
  "decision_gate_review": {
    "DG-1": {"verdict": "CONDITIONAL", "summary": "...", "evidence_ref": "..."},
    "DG-2": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "DG-3": {"verdict": "CONDITIONAL", "summary": "...", "evidence_ref": "..."},
    "DG-4": {"verdict": "CONDITIONAL", "summary": "...", "evidence_ref": "..."},
    "DG-5": {"verdict": "CONDITIONAL", "summary": "...", "evidence_ref": "..."},
    "DG-6": {"verdict": "CONDITIONAL", "summary": "...", "evidence_ref": "..."}
  },
  "focus_reviews": {
    "c1r22_n01_state_input_completeness_and_unknown_evidence_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "c1r22_n02_connected_synthetic_path_and_consumption_preservation_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "c1r22_n03_prefinal_receipt_scope_and_plan_state_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "c1r22_n04_es04_verification_state_separation_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "c1r22_n05_ledger_bound_anchor_reobservation_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "r5_ce_01_10_state_evaluation_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "r4_ce_01_12_recheck_and_negative_controls_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "cumulative_application_order_and_applied_views_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "r2_2_and_r2_1_regression_and_closed_preservation_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "r2_originals_r2_1_r2_2_non_republished_reference_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "preservation_905_and_boundary_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "internal_consistency_and_hash_pin_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  },
  "artifacts_verified": [
    {"artifact_id": "REQUEST", "sha256": "<01-REVIEW-REQUEST.md의 sha256>"},
    {"artifact_id": "r2-3-state-evidence-correction/00-R2-3-CHANGELOG.md", "sha256": "<해당 파일 sha256>"},
    {"artifact_id": "r2-3-state-evidence-correction/contracts/c1-r2-3-state-input-completeness-contract.json", "sha256": "<해당 파일 sha256>"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2026-12-31T13:30:00Z"
}
```
