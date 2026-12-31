# 01 — IAAS C1 상태결합·실패경로 정정 R2.4 (`IAAS-C1-REMEDIATION-DESIGN-01-R2.4`) 독립 기술 검토 요청서 (`IAAS-C1-REMEDIATION-DESIGN-PILOT-026`)

- 케이스 ID: `IAAS-C1-REMEDIATION-DESIGN-PILOT-026` · 파일럿 ID: `IAAS-C1-REMEDIATION-DESIGN-PILOT-026` · 작업 단위: `IAAS-C1-REMEDIATION-DESIGN-01-R2.4` — **C1 상태결합·실패경로 정정 R2.4 제한적 정정본(29파일, 664,141 B)** 독립 검토 의견 요청
- 검토 단계: **C1 보완형 설계 스레드(`c1-remediation-design-01`) round 7** — Round 6 최종 판정(`IAAS-C1-REMEDIATION-DESIGN-R2-3-PILOT-025-R6`, `FAIL · RETURN_FOR_NARROW_STATE_BINDING_AND_BRANCH_PARITY_CORRECTION_R2_4`)에 대한 **R2.4 단일 제한적 상태결합·실패경로 정정 응답**입니다. `IAAS-BRIDGE-01`(Round 10 `PASS`), `READINESS-01`(종결), `EL-R1`(종결), `D-03`과 별개입니다.
- 직전 제출(부모 IAAS 케이스): `IAAS-C1-REMEDIATION-DESIGN-PILOT-025` — 게시 커밋 **`71a143a0e9fd72f7d28b0a24a12a8162f258fb21`** (`iaas-c1-remediation-r2-3-pilot-025/`, 33파일 = R2.3 산출물 30파일 843,358 B + 제어 3파일) · `message_id` `MSG-dc0b450e862f1390257bae4df8ab2a6d` — **무변경, 재게시하지 않음**.
- 손자 부모 참조(그랜드페어런트): `IAAS-C1-REMEDIATION-DESIGN-PILOT-024` — 게시 커밋 **`9ac5245362ec09d0fad278a6a0e15aaa0d070a77`** (`iaas-c1-remediation-r2-2-pilot-024/`, 35파일 = R2.2 산출물 32파일 475,631 B + 제어 3파일) — **무변경, 재게시하지 않음**.
- 그레이트그랜드페어런트: `IAAS-C1-REMEDIATION-DESIGN-PILOT-023` — 게시 커밋 **`dd2727a04ec8ebb019f2fa4669d8a769edbb12c8`** (`iaas-c1-remediation-r2-1-pilot-023/`, 34파일 = R2.1 산출물 31파일 397,297 B + 제어 3파일) — **무변경, 재게시하지 않음**.
- 원본 참조(최초 R2): `IAAS-C1-REMEDIATION-DESIGN-PILOT-022` — 게시 커밋 **`c90dbcafc27fb422e255cb0178a4c62b76d1ba03`** (`iaas-c1-remediation-r2-pilot-022/`, 81파일 = R2 원본 78파일 3,560,817 B + 제어 3파일) — **무변경, 재게시하지 않음**.
- **R2 원본 78파일, R2.1 산출물 31파일, R2.2 산출물 32파일, R2.3 산출물 30파일은 이번 게시물에 재게시하지 않습니다(`r2_78_files_republished: false`, `r2_1_31_files_republished: false`, `r2_2_32_files_republished: false`, `r2_3_30_files_republished: false`).** R2 원본은 커밋 `c90dbcafc27fb422e255cb0178a4c62b76d1ba03`의 `iaas-c1-remediation-r2-pilot-022/`(R2-A `r2-a-sequence-ledger/` 24 · R2-B `r2-b-auth-binding/` 22 · R2-C `r2-c-manifest-prea/` 32)로, R2.1 유효 정정은 커밋 `dd2727a04ec8ebb019f2fa4669d8a769edbb12c8`의 `iaas-c1-remediation-r2-1-pilot-023/`(R2.1 산출물 31파일)로, R2.2 유효 정정은 커밋 `9ac5245362ec09d0fad278a6a0e15aaa0d070a77`의 `iaas-c1-remediation-r2-2-pilot-024/`(R2.2 산출물 32파일)로, R2.3 유효 정정은 부모 커밋 `71a143a0e9fd72f7d28b0a24a12a8162f258fb21`의 `iaas-c1-remediation-r2-3-pilot-025/`(R2.3 산출물 30파일 — R2.3 `PATCH-R2-3-01` 누적 적용 뷰·**R2.4 패치 `PATCH-R2-4-01`의 베이스**)로 그대로 참조합니다.
- 회신 대상: Astra Round 6 보고서(`IAAS-C1-REMEDIATION-DESIGN-R2-3-PILOT-025-R6`, `reply-raw.txt` 2,391줄, 112,058 B, sha256 `1cebbb59dfea10802aadd657e1e24be9d0796894d7bcbad0a54164f7255ad558`, Handover v14.17, 검토 기준 시각 2026-12-31 22:53:51 KST) — 판정 `FAIL`, **Round 5 기존 지적 `C1R22-N01~N05`: CLOSED 4(`C1R22-N01`·`C1R22-N03`·`C1R22-N04`·`C1R22-N05`) / PARTIAL 1(`C1R22-N02`) / OPEN 0**, **신규 4건 `C1R23-N01~N04` — Critical 0 / High 2 / Medium 2**, `R2.3-MR-01~04` ACCEPTED 2 / PARTIAL 2, 권고 처분 `RETURN_FOR_NARROW_STATE_BINDING_AND_BRANCH_PARITY_CORRECTION_R2_4` · 권고 다음 작업 단위 `IAAS-C1-REMEDIATION-DESIGN-01-R2.4`, 필수 반례 `R6-CE-01~08`, 자료 요청 `R2.4-MR-01~04`
- 기준선: `IAAS-BRIDGE-01-R8.1-PILOT-019` Round 10 `PASS`(합성·정적, 커밋 `5773d6b64f75a1cf2f495031ee9e2eba99127dab`) · `C1 = PARTIAL` · `C1_CURRENT_STATE = UNCONFIRMED` · `C2`(자택 PC/WSL) 제외(2026-12-29 HK 결정) · `C3` 미검토 · `D-03` 완전 분리
- 최종 승인자: `HK`(단독) · **`approval_issued: false`** · **`REAL_EXECUTION_LAYER_READY=false`** · **`PRE_A=NOT_RUN`** · **`HK_D7=NOT_ISSUED`** · **`EXECUTION=BLOCKED`** · **실제 제품 663건 `NOT_RUN`** · **`d03_isolated: true`** · **`d03_mixed: false`** · **`iaas_only: true`** · **`execution_count: 0`** · **`real_regression_663_executed: 0`** · `additional_charge_ceiling_microusd: 0` · `actual_billing_microusd: null` · **폐쇄 주장 수준: "설계·계약·상태 계산 수준이며 Astra Round 7 독립 검토 전 최종 확정 아님"**
- 생성: 2026-12-31T15:11:56Z · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 중계: `HK`
- `message_id`: `MSG-c7e3a96f82d0ac6b5d353024aa7faab1` (`00-CASE-MANIFEST.json`의 `message_id`와 동일)
- 이 폴더의 `r2-4-state-binding-correction/` **29파일**은 `/workspace/downloads/iaas-c1-r2-4-state-binding-correction-20261231/` 원본 **바이트 그대로**입니다(원본 `SHA256SUMS.txt` 자기 제외 **27/27 OK** — R2-B 체크섬 제외 규칙과 동일하게 `SHA256SUMS.txt`와 검증 후 생성된 `evidence/sha256sums-check.txt`를 제외한 27항목). 상위 `SHA256SUMS.txt`는 31항목 = 제어 2파일 + 원본 29파일, 자기 제외·비순환입니다. 승인 발급은 하지 않으며, **검토 의견만** 회신해 주세요.
- 이 게시물은 **IAAS 전용**입니다(`D-03` 감사 폴더·산출물과 무관·미혼합, `d03_isolated: true`, `d03_mixed: false`).
- 이 폴더를 추가하는 커밋의 부모(git parent)는 **`535c6a93be52b044387d887929348085901cfe87`**(현재 `main` HEAD = D-03 P2-R15 게시 커밋, `parent_commit`, 무변경)이고, `parent_iaas_commit`은 **`71a143a0e9fd72f7d28b0a24a12a8162f258fb21`**(`IAAS Pilot-025` 게시 커밋)입니다. 이번 커밋은 새 폴더 `iaas-c1-remediation-r2-4-pilot-026/`만 추가하고 기존 `iaas-*`·`d03-*` 폴더들은 수정·삭제하지 않습니다.
- **링크는 커밋 고정 `raw` URL만 사용합니다**(일반 `github.com` 폴더 화면(`tree`) 링크는 쓰지 않습니다).

## 0. 목적과 회신 요청 (요약)

1. Astra Round 6가 지적한 **신규 4건 `C1R23-N01~N04` (Critical 0 · High 2 · Medium 2)** 을 하나의 R2.4 제한적 상태결합·실패경로 정정본으로 정리했습니다. Round 6 §21이 요청한 대로 **R2 원본 78파일, R2.1 산출물 31파일, R2.2 산출물 32파일, R2.3 산출물 30파일을 반복 제출하지 않고**, 4건과 직접 관련된 R2.4 계약 3종 + 색인(`contracts/`)·누적 패치 1종(`patches/PATCH-R2-4-01.json`)·픽스처 2종(`fixtures/`)·R6-CE/R4-CE/R5-CE 재평가·회귀 결과(`evidence/`)·통합 검사기(`verify_r2_4_integrated.py`)·유효 산출물 대응표(`02-VALID-ARTIFACT-MAP.md`)만 제출합니다. 변경점과 직접 관련된 반례(`R6-CE-01~08`)와 `R5-CE-01~10`·`R4-CE-01~12` 재평가만 독립 검토해 주세요.
2. **기존 종결 항목은 재개하지 않습니다**: Round 6에서 `CLOSED`로 판정된 `C1R22-N01`·`C1R22-N03`·`C1R22-N04`·`C1R22-N05`, R2.2 `CLOSED`(`C1R21-N02`·`C1R21-N03`), R2.1 `CLOSED`(`C1R2-N02`·`N04`·`N06`), 이전 `CLOSED` 항목(`C1R1-N02`·`N04`·`N05`·`N06`·`N08`·`N09`, `C1D-N01`·`N04`·`N09`·`N12`·`N14`·`N15`·`N16`·`N17`·`N18`), 그리고 `BRIDGE-01 R8.1`·`READINESS-01`·`EL-R1`은 재개가 필요 없습니다. Round 6에서 `PARTIAL`로 남은 `C1R22-N02`와 R2.2 `PARTIAL`(`C1R21-N01`·`C1R21-N04`), R2.1 `PARTIAL`(`C1R2-N01`·`N03`·`N05`)은 이번 신규 4건(`C1R23-N01`·`N02`·`N03`·`N04`와 직접 연결)과 직접 관련된 부분만 다루었습니다. Round 6 §17의 **변경 금지·유지 사항** — GO 3판정(`CANDIDATE_PRESTART_ALLOWED`·`GO_RELEASE_ALLOWED`·`GO_RECORD_ACCEPTED`) 분리, 후보 1 dispatch 단일화(S09 단일 지점·S10 재평가 금지), GO 사후 8불변조건, 명시적 자격 범위 그룹, S06 소비 → S07 A1 → S08 VM-2 재검증 원칙, 승인 재사용 금지, 미확인 상태 자동 재개 금지, HK 통제 저장소의 기계 쓰기 금지 — 은 **변경하지 않았습니다**(검사 `H-03`, `H-05`, `H-06`).
3. R2.4의 핵심 정정을 중점 확인해 주세요:
   - **`C1R23-N01` (High) — 자격 원소 엄격 boolean 타입 검사**: `classify_atom_status()`가 값을 `TRUE`(정확한 `type(v) is bool` true만) / `FALSE`(정확한 boolean false) / `MISSING`(키 누락) / `UNKNOWN`(null) / `INVALID_TYPE`(문자열·숫자·배열·객체)으로 분류한다. `evaluate_dispatch_eligibility_r2_4()`는 적용 뷰 `DISPATCH_ELIGIBLE.all_of` **17원소**를 13개 상태 입력 원소 + 4개 동적 원소로 나눠 평가하고 `TRUE` 이외(INVALID_TYPE·FALSE·UNKNOWN·MISSING)가 하나라도 있으면 `DISPATCH_ELIGIBLE=false`로 차단한다(`INVALID_ATOM_TYPE`, `invalid_type_atoms`, `unknown_atoms`, `missing_atoms`, `false_atoms`, `atom_status`, `atom_values` 기록). `evaluate_consumption_eligibility_r2_4()`는 소비 자격식 **20원소**와 **`first_entry_confirmed` 주입**에 같은 엄격 규칙을 적용한다(문자열 `"false"` 등은 `INVALID_ATOM_TYPE`으로 소비 불허). R2.3 L766의 `bool(state_atoms.get(a))` 경로와 L699–700의 `bool(state["first_entry_confirmed"])` 경로를 제거했다. `PATCH-R2-4-01`은 R2.3 적용 뷰에 `/DISPATCH_ELIGIBLE/atom_type_rule_r2_4`·`/CONSUMPTION_ELIGIBLE/atom_type_rule_r2_4`·`/r2_4_binding_correction` 표식을 추가하며 **원소 목록 17/20과 이름 집합은 그대로**다(`J-04`).
   - **`C1R23-N02` (High) — 정상·실패 경로 공통 CP-01~05 상태 전이**: `run_connected_prefix_cp01_cp05()`가 소비 상태(CRR·CRO·소비 레코드·A1)를 만드는 **유일한 공통 전이 함수**다 — CP-01 `S04_ENTRY` 최초성 → CP-02 `evaluate_consumption_eligibility_r2_4`(ES04·실효 권한·`CONSUMPTION_ELIGIBLE` 검증) → CP-03 합성 CRR → CP-04 합성 소비 확정 → CP-05 합성 A1 고정. CP-01·CP-02 실패 시 즉시 종료(합성 전이 0). 정상 경로(`run_connected_normal_path_r2_4()`, CP-06~CP-10)와 실패 분기(`run_connected_failure_branch()`: `es04_fail_at_cp02`·`s08_normal`·`s08_run_identity_mismatch`·`s08_revalidation_fail`) 모두 **같은 공통 접두**를 호출하고 분기 이후만 다르다. 실패 전용 소비 생성 함수 `consume_to_s07()`을 제거했고 `approval_consumed` 증가 지점은 공통 접두 1곳뿐이다(`C-08` 정적 확인). `blocked`는 계산값에서 파생하며 고정 `true`를 쓰지 않는다. 사전 소비 주입 시험은 `evaluation_mode="PRECONSUMED_FIXTURE_UNIT_TEST"`로 연결 실패 분기(`CONNECTED_END_TO_END_FAILURE_PATH`)와 분리 표기한다(`F-04`).
   - **`C1R23-N03` (Medium) — 소비 요청 신원 전파 사슬 · CP-02 상태 핀·판정 근거**: `verify_request_identity_chain()`이 `HSA_P1_PRE_ASSIGNED = S05_CRR = S06_CRO_CONSUMPTION = S07_A1 = S08_REVALIDATION_TARGET` 동일성과 HSA-P1 값 일치를 확인한다. CP-03 합성 CRR의 `consumption_request_id`는 fixture 복사가 아니라 **`state.hsa_record.pre_assigned_consumption_request_id`에서 생성**하고, CP-04 소비 결합·CP-05 A1 `bound_consumption_request_id`·CP-06 S08 `consumption_binding.consumption_request_id`가 어긋나면 `REQUEST_IDENTITY_MISMATCH`로 그 단계에서 거부한다(소비 확정 0). CP-02는 입력 상태 핀(`input_state_sha256`, CP-01 출력과 동일)·판정 근거 핀(`decision_evidence_sha256`, `decision_evidence` 레코드의 canonical sha)·출력 상태 핀(`output_state_sha256`, CP-03 입력과 동일)을 모두 비-null로 기록하며, `cp02_evidence_complete()`가 누락·핀 불일치·직전 출력 미연결을 검사해 하나라도 있으면 `CONNECTION_EVIDENCE_INCOMPLETE`로 `all_pass=false`·`full_normal_reachability=false`로 정상 도달 PASS를 금지한다.
   - **`C1R23-N04` (Medium) — Phase-1·Phase-2 공통 소비 상태 결정표 `R2.4_COMMON_V1`**: `compute_predicates_r2_4()`가 `a1_evidence_state`(PRESENT / ABSENT_VERIFIED / UNKNOWN)와 `consumption_evidence_conflict`(공통 기록 3종 모두 ABSENT_VERIFIED ∧ A1 증거 PRESENT)를 Phase-1·Phase-2 모두 계산한다. `derive_consumption_state_r2_4()` 단일 공통 결정표(7행)로 **`NOT_CONSUMED`는 `Phase-1 ∧ CRR·CRO·소비 레코드 모두 ABSENT_VERIFIED ∧ a1_evidence_state==ABSENT_VERIFIED ∧ 과거 시도 근거 없음`일 때만** 출력한다. (i) 독립 A1 존재 → `CONSUMED_CONFIRMED_BY_ANCHOR` + `CONSUMPTION_EVIDENCE_CONFLICT`, (ii) A1 증거 확인 불가 → `UNKNOWN` + `A1_EVIDENCE_UNKNOWN` + `CONSUMPTION_EVIDENCE_CONFLICT`, (iii) 과거 시도 근거 충돌 → `UNKNOWN` + `PRIOR_ATTEMPT_EVIDENCE_CONFLICT` + `PRIOR_ATTEMPT_EVIDENCE_ABSENCE_MAY_BE_REPO_LOSS`, (iv) Phase-2는 `NOT_CONSUMED` 계열 값을 출력하지 않는다. 충돌 시 `reuse_state=REUSE_FORBIDDEN`, `auto_resume_state=DISABLED`, `approval_must_not_become_unconsumed=true` 유지.
4. **누적 적용 순서(명시)**: ① `PILOT-022` 원본(R2 원본 78파일, 커밋 `c90dbcafc27fb422e255cb0178a4c62b76d1ba03` — 무변경 참조) → ② `PILOT-023` 유효 정정(R2.1 `PATCH-01~07` 적용 뷰 31파일, 커밋 `dd2727a04ec8ebb019f2fa4669d8a769edbb12c8` — 무변경 베이스) → ③ `PILOT-024` 유효 정정(R2.2 `PATCH-R2-2-01~03` 누적 적용 뷰 32파일, 커밋 `9ac5245362ec09d0fad278a6a0e15aaa0d070a77` — 무변경 베이스) → ④ `PILOT-025` 유효 정정(R2.3 `PATCH-R2-3-01` 누적 적용 뷰 30파일, 커밋 `71a143a0e9fd72f7d28b0a24a12a8162f258fb21` — 무변경 베이스, 적용 뷰 `be89bf9ef9ce80f306ddda83b4ed22804bd4711265823b926ec44f44a7303fed` 25,157 B) → ⑤ **R2.4 추가 정정(`PILOT-026` 게시): `PATCH-R2-4-01`을 ④의 R2.3 `PATCH-R2-3-01` 누적 적용 뷰 사본(`be89bf9e…`, 25,157 B) 위에 누적 적용(완전 교체 아님)** → 적용 뷰 sha256 `b67084d046060568413d78e1430956d87d63f068b517b34ba4c4a1266983b5bb` / **26,595 B**(엄격 타입 규칙 표식 추가, 원소 17/20 불변). R2.4 계약 3종이 R2.3 계약의 해당 절을 supersede합니다(`supersedes.*.sha256` 핀 일치 `H-04`). R2.1 적용 뷰 7종·R2.2 누적 적용 뷰 3종·R2.3 누적 적용 뷰 1종은 재계산으로 무변경 일치(`A-07`, `A-09`, `A-10`)합니다.
5. R2.4가 각 신규 결함의 종결 조건을 실제로 충족하는지, 트랙 간 정합성, 공통 전이·요청 신원 사슬·소비 상태 결정표·적용 뷰의 정합성, 설계에 숨은 전제·신규 결함·회귀 위험이 없는지 **원문 문서·수치·해시 핀 기준으로** 독립 검토해 주세요. 각 결함 `C1R23-N01~C1R23-N04`는 `CLOSED`/`PARTIAL`/`OPEN`/`NOT_VERIFIED` 중 하나로, 추가 자료 요청 `R2.4-MR-01~R2.4-MR-04` 각각은 `ACCEPTED`/`PARTIAL`/`MISSING` 중 하나로 판정해 주세요.
6. **회신 형식**: 기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `round: 7`, `approval_issued: false`)를 붙여 달라. 요약 JSON 블록에는 `finding_disposition_review`(`C1R23-N01~N04` 4키), `r2_4_mr_review`(`R2.4-MR-01~04` 4키), `decision_gate_review`(DG-1~DG-6), `focus_reviews`(12개 핵심 검토 항목)를 포함해 주세요. 전체 형식은 이 문서 맨 끝 **「회신 형식 (요청)」** 절에 있습니다.
7. **GitHub 본문 접근 차단 시**: 이 문서나 하위 폴더 문서를 GitHub raw URL로 읽지 못하는 상황이면(`BLOCK`), HK가 게시본 32파일 전체(원본 29파일 + 제어 3파일)를 별도 원문 묶음으로 전달할 수 있습니다. GitHub 접근이 가능하면 이 문서의 커밋 고정 raw URL을 기준으로 검토해 주세요. R2.3 산출물 30파일은 부모 커밋 `71a143a0e9fd72f7d28b0a24a12a8162f258fb21`의 `iaas-c1-remediation-r2-3-pilot-025/`에서, R2.2 산출물 32파일은 커밋 `9ac5245362ec09d0fad278a6a0e15aaa0d070a77`의 `iaas-c1-remediation-r2-2-pilot-024/`에서, R2.1 산출물 31파일은 커밋 `dd2727a04ec8ebb019f2fa4669d8a769edbb12c8`의 `iaas-c1-remediation-r2-1-pilot-023/`에서, R2 원본 78파일은 커밋 `c90dbcafc27fb422e255cb0178a4c62b76d1ba03`의 `iaas-c1-remediation-r2-pilot-022/`에서 같은 방식으로 읽을 수 있습니다.

이 요청은 **독립 기술 검토 의견 수집**용입니다. 승인 발급, 실제 제품 663건 실행, 운영 권한 확대, 게이트 상태 승격, 조직·저장소 설정 변경, 신규 자격 발급은 요청 범위가 아닙니다. 이 설계 패키지는 **승인 기록·환경 지정서·실행 권한이 아니며**, 실제 제품 `663건`은 `NOT_RUN`(실행 0회), `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=false`, `PRE_A=NOT_RUN`, `HK_D7=NOT_ISSUED`, `EXECUTION=BLOCKED` 상태를 유지합니다.

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 HK가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다. `00-CASE-MANIFEST.json`의 `files[]`에도 파일별 `raw_url`과 `sha256`이 들어 있습니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-CASE-MANIFEST.json` (매니페스트) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-4-pilot-026/00-CASE-MANIFEST.json` |
| `01-REVIEW-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-4-pilot-026/01-REVIEW-REQUEST.md` |
| `SHA256SUMS.txt` (상위 체크섬, 31항목 = 제어 2 + 원본 29, 자기 제외·비순환) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-4-pilot-026/SHA256SUMS.txt` |

### 1.2 `r2-4-state-binding-correction/` — R2.4 제한적 상태결합·실패경로 정정 원본 29파일 (664,141 B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-4-pilot-026/r2-4-state-binding-correction/<경로>`

| 파일 (`r2-4-state-binding-correction/<경로>`) | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `00-R2-4-CHANGELOG.md` | 22,388 | `7095e79e96520a1f06dab0a2188280a723550fcbcfc9aacee214d543e2fed48a` | R2.4 변경 정본(지적 매핑·정정 요점·적용 순서·산출물·검증 결과·잔여 한계·투명 고지) |
| `01-FINDINGS-CLOSURE-MATRIX.json` | 8,728 | `cf391a54262f328465b7c02a935e1c9d20a6824791eaa83b6d735ed9a450f5d9` | C1R23-N01~N04 폐쇄 매트릭스(변경 파일·라인·검사·반례·음성 대조·잔여 한계) |
| `02-VALID-ARTIFACT-MAP.md` | 7,168 | `662ee863e4034dd8e8fdf5fdbf3bad356dbf811015bbcafbfd360b243a52f55c` | R2.4 유효 검사기·계약·패치·fixture·입력 대응표(sha256 핀 포함), R2.4-MR-01~04 대응, 재실행 방법 |
| `03-R6-COUNTEREXAMPLES-R2-4.md` | 6,959 | `9fb14da4915f752a20075caa5449a4c369dfe3a8fc8b3042c040963f31e6c227` | R6-CE-01~08 결과 표 + R4-CE-01~12·R5-CE-01~10 R2.4 재평가 표 + 회귀·진리표 |
| `SHA256SUMS.txt` | 2,835 | `0afc10ddbd32ec51af56fa53be7b5786acb67f128ac006454d97a2a1b134cf70` | R2.4 원본 체크섬 목록 (자기 제외 27항목, 27/27 OK; evidence/sha256sums-check.txt 제외; 원본 그대로) |
| `contracts/c1-r2-4-common-transition-request-binding-contract.json` | 17,052 | `d61a1e5c45eb389bc8fdd55fe26fe112eac794e29a7ac8c78ad845f67ff9825f` | R2.4 정본 계약 N02·N03 — 공통 CP-01~05 상태 전이·요청 신원 사슬(HSA-P1→CRR→CRO·소비→A1→S08)·CP-02 입력/판정/출력 핀·실패 분기·시험 유형 |
| `contracts/c1-r2-4-consumption-state-common-v1-contract.json` | 9,184 | `75ff13b7267aeb0fca25b4eb9bf4a11e8542bbe28917e63d1f71cbe636d0b06d` | R2.4 정본 계약 N04 — Phase-1·Phase-2 공통 소비 상태 결정표 R2.4_COMMON_V1(7행)·NOT_CONSUMED 허용 조건·재사용 금지 |
| `contracts/c1-r2-4-contract-index.json` | 4,312 | `ae7aff944ff619c68fd221648e84be11ea7bd0110e2f786494485b5ba2935071` | R2.4 계약·패치·fixture 색인 (sha256/bytes, 지적 매핑, R2.4-MR-01~04 매핑, 적용 순서) |
| `contracts/c1-r2-4-strict-eligibility-atom-contract.json` | 10,562 | `7cc578efb379d9bd97eeb2a4c36ebcedb0e3c7989ac9bfa7828e63e8560c6f8b` | R2.4 정본 계약 N01 — 엄격 boolean 5상태(TRUE/FALSE/MISSING/UNKNOWN/INVALID_TYPE)·금지 변환 6종·dispatch 17원소/소비 20원소 분류 |
| `evidence/applied-views-r2-4.json` | 6,332 | `6da17b3cb8f8d9424f64781abe4a2c570a42305f04d97231ee363b962e490692` | R2.1 적용 뷰 7종·R2.2 누적 적용 뷰 3종·R2.3 누적 적용 뷰 1종·R2.4 누적 적용 뷰 1종 해시·바이트 기록 (재계산 대조) |
| `evidence/connected-path-transition-log-r2-4.json` | 14,301 | `987e9ac05039ffde01491a64b7a83c52904a7711b26507119b1868a0429703ce` | S04→S09 연결 합성 경로 CP-01~CP-10 전이 로그(단계별 상태 sha 연결·요청 신원 사슬·CP-02 핀·합성 전이 각 1·실제 외부 부작용 전건 0) |
| `evidence/entry-state-truth-table-r2-4.json` | 12,148 | `96b9ed2fa1386ecb0a759821de359413be7a8d1ee477123a0953b2a6bac2a4a3` | R2.4 상태 진실표 S04 14행 + S08 15행 = 29행(계약 규칙 계산, 29/29 일치) |
| `evidence/failure-branch-evaluation-r2-4.json` | 9,550 | `66e2a5c56ffb9e783187e512f003d25fe2cbfd1497be69ba4d4711f69316ff15` | 공통 CP-01~05 이후 실패 분기(es04_fail_at_cp02·s08_normal·s08_run_identity_mismatch·s08_revalidation_fail) 평가 — 접두 동일·분기 이후만 상이·소비 보존 |
| `evidence/parent-cache-contact-and-output-path.json` | 1,538 | `a5bf36e540ed6a96d44e7a4f41b876e4a22d947eb8d33f86319454d1e9669b4f` | R2.3 부모 캐시 접촉 이력 기록(R2.3-PARENT-CACHE-CONTACT-01) + R2.4 격리 임시 사본 실행 정책·부모 경로 쓰기 0·별도 출력 경로 규칙 |
| `evidence/preservation-905-recheck.json` | 278 | `62abd2d82eecf5ff5f8a9a338191b8678fcc133ecf2fe16b157c8721a357ff14` | 905 보존 기준선 재해시 결과 (905엔트리/44,750,230 B, changed 0·missing 0·added 0 = 0/0/0) |
| `evidence/r2-1-regression-run.json` | 831 | `d4f0a1157e958e839c2532cf55e984a4c5500568f12a75494c4d800c6eec7794` | R2.1 검사기 임시 사본 재실행 결과 요약(48/48 PASS·음성 대조 9/9·gate PASS, R2.1 원본 무수정) |
| `evidence/r2-2-regression-run.json` | 762 | `e5e4bde29c24a760978bed928d1d84b089d3238e89ad1acc88c1b7366f299045` | R2.2 검사기 임시 사본 재실행 결과 요약(53/53 PASS·음성 대조 9/9·gate PASS, R2.2 원본 무수정) |
| `evidence/r2-3-regression-run.json` | 1,040 | `d119f20d6026d45c28d5b7a3da6fa582b9a284d7f67e7c3b157a748497d5e610` | R2.3 검사기 임시 사본 재실행 결과 요약(73/73 PASS·음성 대조 5/5·gate PASS, R2.3 원본 무수정) |
| `evidence/r4-ce-01-12-state-evaluation-r2-4.json` | 94,412 | `4907cdade8249760d842ffd9627ea72d67edca53e7d779c554e48dec47e86eea` | R4-CE-01~12 R2.4 재평가 결과(정상 모델 수락 12/12·결함 모델 거부 12/12·일치 12/12; R4-CE-06은 N04 의도 변경) |
| `evidence/r5-ce-01-10-state-evaluation-r2-4.json` | 165,168 | `b0aba80690c93480779f950dd6368c99ee588f6775a1ef8e6e967c0c15d86501` | R5-CE-01~10 R2.4 재평가 결과(정상 모델 수락 10/10·결함 모델 거부 10/10·일치 10/10) |
| `evidence/r6-ce-01-08-state-evaluation.json` | 32,533 | `d5ad579dfb397666a1e0155a352d45f2ccb7ee35666ebf9226135ebe9867f0a4` | R6-CE-01~08 상태 계산 결과(정상 모델 수락 8/8·결함 모델(R2.3) 거부 8/8·일치 8/8·합성 전이·외부 부작용 0) |
| `evidence/r6-ce-run.log` | 1,718 | `6a588098d0d1099b7787c9c7f707d3d40f90b285667f81cd10dc79e79bdd9a60` | R6-CE-01~08 단독 실행 로그 (SUMMARY total=8 match=8 all_pass=True) |
| `evidence/sha256sums-check.txt` | 1,161 | `a3f42a0508d869f773fadbb9500dfc2e42be941fc57543e1636463c9eac87b35` | R2.4 SHA256SUMS 검증 출력 (27/27 OK; 체크섬 대상 제외) |
| `evidence/verification-result.json` | 44,780 | `ab50ec40b58d4f174378956ff2e94d4336090758410f3f64b371d0127b9e039a` | 통합 검사기 실행 결과 — 56검사 56 PASS·양성 52·음성 대조 4/4·연결 경로 도달·진실표 29/29·R6-CE 8/8·R5-CE 10/10·R4-CE 12/12 |
| `evidence/verification-run.log` | 10,395 | `0fe9786b6ceb9695f8bf283022e623ddc0387ae5f4a16c78e94d765ec97c4d95` | 통합 검사기 실행 로그 (56/56 PASS, gate=PASS) |
| `fixtures/fixture-connected-normal-path-r2-4.json` | 7,872 | `4089b712f50638d81695b311d9c6134765ba22c945a9482619e9483899ae563a` | 요청 신원 사슬(HSA-P1=CRR=CRO=C1→A1=S08)·CP-02 핀 기대값·ES04 양성·Phase-2 atoms를 포함한 연결 정상 경로 fixture — R6-CE-01·03·06·07 |
| `fixtures/fixture-r6-ce-inputs.json` | 9,821 | `274d4474755c259addcad5e55379f4255e037732e857f2284f555e566497961a` | R6-CE-01~08 입력·변형·기대값 (비-boolean 자격 원소·실패 변형·요청 불일치·독립 A1·과거 시도 근거) |
| `patches/PATCH-R2-4-01.json` | 3,502 | `384541f332df83142775fd01c6ea0f61c7f02c998e34528148d957b646c1f0f8` | N01 누적 패치 — 적용 뷰에 엄격 타입 규칙 표식(atom_type_rule_r2_4)·r2_4_binding_correction 추가(베이스 R2.3 PATCH-R2-3-01 적용 뷰 be89bf9e… → 적용 뷰 b67084d0… 26,595 B; 원소 17/20 불변) |
| `verify_r2_4_integrated.py` | 156,811 | `da109b2d3046f60fbc9d526c7ccb330769eadf308ca5d464b2b5f99a15746fca` | R2.4 통합 검사기 (56검사, 양성 52·음성 대조 4, 공통 CP-01~05 전이·요청 신원 사슬·CP-02 핀·공통 소비 상태 결정표, R6-CE 8건, R5-CE 10건·R4-CE 12건 재평가, R2.3/R2.2/R2.1 회귀) |
| **합계 29파일** | **664,141** | — | 원본 `sha256sum -c` 27/27 OK(자기 제외) |

### 1.3 참조 커밋의 R2.3 30파일 · R2.2 32파일 · R2.1 31파일 · R2 원본 78파일 (이 게시물에 재게시하지 않음)

- **R2.3 유효 정정(부모 커밋 `71a143a0e9fd72f7d28b0a24a12a8162f258fb21`, `iaas-c1-remediation-r2-3-pilot-025/r2-3-state-evidence-correction/` 30파일 / 843,358 B)** — R2.4 패치의 베이스인 R2.3 `PATCH-R2-3-01` 누적 적용 뷰(`be89bf9e…`, 25,157 B)와 R2.3 계약 4종·검사기·R5-CE 반례가 여기에 있습니다. raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/71a143a0e9fd72f7d28b0a24a12a8162f258fb21/iaas-c1-remediation-r2-3-pilot-025/r2-3-state-evidence-correction/<경로>` (`SHA256SUMS.txt` 28/28 OK)
- **R2.2 유효 정정(커밋 `9ac5245362ec09d0fad278a6a0e15aaa0d070a77`, `iaas-c1-remediation-r2-2-pilot-024/r2-2-entry-evidence-correction/` 32파일 / 475,631 B)** — R2.2 `PATCH-R2-2-01~03` 누적 적용 뷰와 R2.2 계약 4종·검사기·R4-CE 반례. raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/9ac5245362ec09d0fad278a6a0e15aaa0d070a77/iaas-c1-remediation-r2-2-pilot-024/r2-2-entry-evidence-correction/<경로>` (`SHA256SUMS.txt` 30/30 OK)
- **R2.1 유효 정정(커밋 `dd2727a04ec8ebb019f2fa4669d8a769edbb12c8`, `iaas-c1-remediation-r2-1-pilot-023/r2-1-integrated-correction/` 31파일 / 397,297 B)** — R2.1 `PATCH-01~07` 적용 뷰와 R2.1 계약 7종·검사기·반례 15건. raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/dd2727a04ec8ebb019f2fa4669d8a769edbb12c8/iaas-c1-remediation-r2-1-pilot-023/r2-1-integrated-correction/<경로>` (`SHA256SUMS.txt` 29/29 OK)
- **R2 원본(커밋 `c90dbcafc27fb422e255cb0178a4c62b76d1ba03`, `iaas-c1-remediation-r2-pilot-022/`)** — R2-A `r2-a-sequence-ledger/` 24파일 / 887,495 B · R2-B `r2-b-auth-binding/` 22파일 / 910,981 B · R2-C `r2-c-manifest-prea/` 32파일 / 1,762,341 B = **78파일 / 3,560,817 B**, 재해시 78/78 무변경. raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/c90dbcafc27fb422e255cb0178a4c62b76d1ba03/iaas-c1-remediation-r2-pilot-022/<경로>`

### 1.4 먼저 읽을 순서 (권장)

1. `r2-4-state-binding-correction/00-R2-4-CHANGELOG.md` — R2.4 변경 정본(§1 지적 집계·§2 N01~N04 정정 요점·§3 적용 순서와 적용 뷰·§4 R6-CE/회귀·§5 산출물 구성·§6 재현 방법과 주의점·§7 잔여 한계와 경계)
2. `r2-4-state-binding-correction/contracts/` 정본 계약 3종(SSOT) — `c1-r2-4-strict-eligibility-atom-contract.json`(N01) · `c1-r2-4-common-transition-request-binding-contract.json`(N02·N03) · `c1-r2-4-consumption-state-common-v1-contract.json`(N04) + `c1-r2-4-contract-index.json`
3. `r2-4-state-binding-correction/02-VALID-ARTIFACT-MAP.md` — 유효 검사기·계약·패치·fixture·입력 대응표(sha256 핀 포함), `R2.4-MR-01~04` 대응, 재실행 방법
4. `r2-4-state-binding-correction/patches/PATCH-R2-4-01.json` — N01 누적 패치(R2.3 `PATCH-R2-3-01` 적용 뷰 `be89bf9e…` → 적용 뷰 `b67084d0…` 26,595 B)
5. `r2-4-state-binding-correction/fixtures/` — `fixture-connected-normal-path-r2-4.json`(요청 신원 사슬·CP-02 핀 기대값) · `fixture-r6-ce-inputs.json`(R6-CE-01~08 입력·변형·기대값)
6. `r2-4-state-binding-correction/03-R6-COUNTEREXAMPLES-R2-4.md` — `R6-CE-01~08` 결과 표 + `R4-CE-01~12`·`R5-CE-01~10` R2.4 재평가 표
7. `r2-4-state-binding-correction/01-FINDINGS-CLOSURE-MATRIX.json` — `C1R23-N01~N04` 폐쇄 매트릭스(변경 파일·라인·검사·반례·음성 대조·잔여 한계)
8. `r2-4-state-binding-correction/verify_r2_4_integrated.py` · `evidence/verification-result.json` · `evidence/verification-run.log` · `evidence/r6-ce-run.log` — 통합 검사기(56검사)와 실행 결과
9. `r2-4-state-binding-correction/evidence/` — `r6-ce-01-08-state-evaluation.json` · `connected-path-transition-log-r2-4.json` · `failure-branch-evaluation-r2-4.json` · `r4-ce-01-12-state-evaluation-r2-4.json` · `r5-ce-01-10-state-evaluation-r2-4.json` · `entry-state-truth-table-r2-4.json` · `applied-views-r2-4.json` · `r2-3-regression-run.json` · `r2-2-regression-run.json` · `r2-1-regression-run.json` · `preservation-905-recheck.json` · `parent-cache-contact-and-output-path.json` · `sha256sums-check.txt`

## 2. R2.4 보완 요약 — `C1R23-N01~N04` (4/4) 1:1 매핑

### 2.1 `C1R23-N01~N04` 1:1 요약 (상세는 `00-R2-4-CHANGELOG.md`·정본 계약)

| ID | 최종 심각도 | 결함(원문 요약) | R2.4 정정 | 정본 계약·패치·반례 | 검사 |
|---|---|---|---|---|---|
| `C1R23-N01` | **High** | dispatch 자격식의 비동적 원소를 `bool(state_atoms.get(a))`로 변환해 문자열 `"false"`·숫자 1·객체 등이 참으로 승격. 소비 자격식 `first_entry_confirmed` 주입에도 `bool()` 존재 | `classify_atom_status()` 5상태(TRUE/FALSE/MISSING/UNKNOWN/INVALID_TYPE, 정확한 `type(v) is bool` true만 TRUE), dispatch 13+4=17원소·소비 자격식 20원소·`first_entry_confirmed` 주입에 동일 엄격 규칙, `INVALID_ATOM_TYPE`·`invalid_type_atoms` 기록, `bool()` 변환 제거, `PATCH-R2-4-01`(엄격 타입 규칙 표식만 추가·원소 17/20 불변) | `contracts/c1-r2-4-strict-eligibility-atom-contract.json` · `patches/PATCH-R2-4-01.json` · `R6-CE-01·05` | `B-01~B-05`, `F-01`, `F-03`, `J-01`, `J-04` |
| `C1R23-N02` | **High** | 실패 경로 준비 함수 `consume_to_s07()`이 ES04·실효 권한·`CONSUMPTION_ELIGIBLE` 검증을 건너뛰고 CRR·소비·A1 생성. `dispatch_atom_false` 분기가 `blocked=true` 고정 | `run_connected_prefix_cp01_cp05()` 단일 공통 전이(CP-01 최초성 → CP-02 평가 → CP-03 CRR → CP-04 소비 → CP-05 A1)를 정상·실패 경로 모두 호출, `consume_to_s07()` 제거(소비 확정 증가 지점 1곳), `blocked`는 계산값 파생(고정 true 제거), 시험 유형 분리(`PRECONSUMED_FIXTURE_UNIT_TEST` vs `CONNECTED_END_TO_END_FAILURE_PATH`) | `contracts/c1-r2-4-common-transition-request-binding-contract.json` · `verify_r2_4_integrated.py` · `R6-CE-02·06` · `R5-CE-06` | `C-01~C-08`, `F-01`, `F-03`, `G-05`, `J-01`, `J-02` |
| `C1R23-N03` | **Medium** | HSA-P1 사전 소비 요청과 후속 CRR·CRO·소비·A1 직접 결합 부족. CP-02 입력·출력 상태 해시 null, C-03이 null 인접 비교 생략 | 요청 신원 사슬 `HSA_P1_PRE_ASSIGNED = S05_CRR = S06_CRO_CONSUMPTION = S07_A1 = S08_REVALIDATION_TARGET` — CP-03 CRR은 HSA-P1 값에서 생성, CP-04/05/06 불일치 시 `REQUEST_IDENTITY_MISMATCH` 거부. CP-02는 입력 상태 핀·판정 근거 핀(`decision_evidence` canonical sha)·출력 상태 핀 모두 비-null 기록, 누락 시 `CONNECTION_EVIDENCE_INCOMPLETE`로 정상 도달 PASS 금지 | `contracts/c1-r2-4-common-transition-request-binding-contract.json` · `fixtures/fixture-connected-normal-path-r2-4.json` · `R6-CE-03·07` | `D-01~D-05`, `F-01`, `F-03`, `J-01` |
| `C1R23-N04` | **Medium** | Phase-1 소비 상태가 CRR·CRO·소비 레코드 3개 부재만으로 `NOT_CONSUMED` 반환(독립 A1·과거 시도 근거 무시) | Phase-1·Phase-2 공통 소비 상태 결정표 `R2.4_COMMON_V1`(7행). `NOT_CONSUMED`는 `Phase-1 ∧ 공통 기록 3종 ABSENT_VERIFIED ∧ a1_evidence_state==ABSENT_VERIFIED ∧ 과거 시도 근거 없음`일 때만. 독립 A1 → `CONSUMED_CONFIRMED_BY_ANCHOR`+`CONSUMPTION_EVIDENCE_CONFLICT`, A1 증거 미확인 → `UNKNOWN`+`A1_EVIDENCE_UNKNOWN`+충돌, 과거 시도 충돌 → `UNKNOWN`+`PRIOR_ATTEMPT_EVIDENCE_CONFLICT`; Phase-2는 `NOT_CONSUMED` 미출력, 재사용·자동재개 금지 | `contracts/c1-r2-4-consumption-state-common-v1-contract.json` · `verify_r2_4_integrated.py` · `R6-CE-04·08` | `E-01~E-05`, `F-01`, `F-03`, `G-06`, `J-01` |

- `R6-CE-01~08` 요약(상세 `03-R6-COUNTEREXAMPLES-R2-4.md`): R6-CE-01 dispatch 원소 `CURRENT_EXECUTION_ENVIRONMENT_REVALIDATED="false"` → `INVALID_TYPE`·`DISPATCH_ELIGIBLE=false`·EOL 0·dispatch 0(R2.3은 bool 승격으로 참) · R6-CE-02 ES04-03 FAIL + S08 실패 변형 요청 → 공통 CP-02 종료, 전이 0/0/0/0/0(R2.3 `consume_to_s07`은 CRR·소비·A1 1/1/1) · R6-CE-03 HSA-P1 `CRQ-001`·후속 `CRQ-002` → CP-04 `REQUEST_IDENTITY_MISMATCH`, 소비 0·A1 0·CRR 1(R2.3은 10단계 통과) · R6-CE-04 Phase-1 기록 부재 + 독립 A1 앵커 → `CONSUMED_CONFIRMED_BY_ANCHOR`·`CONSUMPTION_EVIDENCE_CONFLICT`·BLOCKED·`REUSE_FORBIDDEN`(R2.3은 `NOT_CONSUMED`) · R6-CE-05 숫자 1·`"UNKNOWN"`·객체·배열·null·false + 13개 상태 입력 원소 × 잘못된 자료형 4종 전수 + 소비 자격식 `first_entry_confirmed="false"`·원소 1 → 전부 거부(R2.3은 bool 승격 참) · R6-CE-06 CP-01~05 후 S08 정상·신원 불일치·재검증 실패 → 접두 5단계 해시·판정 동일, 분기만 상이, 소비 보존(R2.3은 공통 접두 없음) · R6-CE-07 CP-02 입력/출력/판정 근거 핀 누락 3변형 → 연결 증거 불완전·`all_pass=false`·정상 도달 PASS 금지(R2.3 게시 로그 CP-02 해시 null) · R6-CE-08 과거 시도 근거(seq 2) 충돌 + 기록 부재 → `UNKNOWN`·`PRIOR_ATTEMPT_EVIDENCE_CONFLICT`·BLOCKED·`REUSE_FORBIDDEN`(R2.3은 `NOT_CONSUMED`). 시험 유형: `CONNECTED_END_TO_END_FAILURE_PATH` = R6-CE-01·02·03·06·07, `STATE_EVALUATION` = R6-CE-04·05·08, 사전 소비 주입 단위시험 표기 `PRECONSUMED_FIXTURE_UNIT_TEST`는 연결 경로 증거와 분리(F-04).
- R6-CE-06의 사전 소비 상태 주입 변형은 `PRECONSUMED_FIXTURE_UNIT_TEST`로 표기되며 연결 경로 통과 증거로 사용하지 않습니다.

### 2.2 추가 자료 요청 `R2.4-MR-01~04` 대응 (Astra Round 6 §21)

| 요청 ID | 요청 자료 | R2.4 산출물 | 상태 |
|---|---|---|---|
| R2.4-MR-01 | 소비·dispatch 자격식의 엄격한 boolean 검증과 MISSING·UNKNOWN·INVALID_TYPE 구분 (`R6-CE-01,05` 포함) | `contracts/c1-r2-4-strict-eligibility-atom-contract.json`(5상태 분류·금지 변환 6종·17원소 분류) · `fixtures/fixture-r6-ce-inputs.json` · `evidence/r6-ce-01-08-state-evaluation.json#R6-CE-01,05` | 포함 |
| R2.4-MR-02 | 정상·실패 변형 공통 CP-01~05 상태 전이, ES04 실패 시 전이 0, 소비 확정 이후 S08 실패에서만 소비 보존 (`R6-CE-02,06` 포함) | `contracts/c1-r2-4-common-transition-request-binding-contract.json` · `verify_r2_4_integrated.py` · `evidence/failure-branch-evaluation-r2-4.json` · `evidence/r6-ce-01-08-state-evaluation.json#R6-CE-02,06` | 포함 |
| R2.4-MR-03 | HSA-P1 사전 지정 요청부터 합성 CRR·CRO·소비·A1·S08까지 동일 요청 식별자 결합과 CP-02 입력·판정·출력 근거 연결 (`R6-CE-03,07` 포함) | `contracts/c1-r2-4-common-transition-request-binding-contract.json` · `fixtures/fixture-connected-normal-path-r2-4.json` · `evidence/connected-path-transition-log-r2-4.json` · `evidence/r6-ce-01-08-state-evaluation.json#R6-CE-03,07` | 포함 |
| R2.4-MR-04 | 독립 A1·과거 시도 충돌 Phase-1 상태와 미확정 상태 검증, 기존 회귀, 음성 대조 유형 구분, 별도 출력 재현, 부모 캐시 접촉 이력과 재발 방지 (`R6-CE-04,08` 포함) | `contracts/c1-r2-4-consumption-state-common-v1-contract.json` · `evidence/r6-ce-01-08-state-evaluation.json#R6-CE-04,08` · `evidence/r2-3-regression-run.json` · `evidence/r2-2-regression-run.json` · `evidence/r2-1-regression-run.json` · `evidence/preservation-905-recheck.json` · `evidence/parent-cache-contact-and-output-path.json` · `SHA256SUMS.txt` | 포함 |

### 2.3 누적 적용 순서와 적용 뷰 해시

| R2.4 패치 | 베이스(R2.3 패치·적용 뷰) | 대상 R2 원본 | 지적 | R2.4 적용 뷰 sha256 | R2.4 뷰 B |
|---|---|---|---|---:|---:|
| `PATCH-R2-4-01` | `PATCH-R2-3-01` · `be89bf9ef9ce80f3…` (25,157 B) | `c1-r2a-eligibility-separation-contract.json` | `C1R23-N01`(N02·N03·N04 결합 표식) | `b67084d046060568413d78e1430956d87d63f068b517b34ba4c4a1266983b5bb` | 26,595 |

- 적용 순서: `PILOT-022` R2 원본(무변경 참조) → `PILOT-023` R2.1 `PATCH-01~07` 적용 뷰(무변경) → `PILOT-024` R2.2 `PATCH-R2-2-01~03` 누적 적용 뷰(무변경) → `PILOT-025` R2.3 `PATCH-R2-3-01` 누적 적용 뷰(무변경, `be89bf9e…` 25,157 B) → `PILOT-026` R2.4 `PATCH-R2-4-01` 누적 적용(완전 교체 아님) → `b67084d0…` 26,595 B. `DISPATCH_ELIGIBLE.all_of` 17원소·`CONSUMPTION_ELIGIBLE.all_of` 20원소와 이름 집합은 R2.3 그대로이며 엄격 타입 규칙 표식만 추가됩니다(`J-04`).
- 직전 R2.1 적용 뷰 7종(`PATCH-01~07`)·R2.2 누적 적용 뷰 3종(`PATCH-R2-2-01~03`)·R2.3 누적 적용 뷰(`PATCH-R2-3-01`)는 매 실행 재계산 대조 결과 전건 일치합니다(`evidence/applied-views-r2-4.json`, `A-07`·`A-09`·`A-10`).
- R2.4 계약 3종의 `supersedes.*.sha256`은 실제 R2.3 계약 파일 해시와 일치합니다(`H-04`).
- R2.4 원본 29파일은 ① `PILOT-022` R2 원본(78파일, 3,560,817 B) ② `PILOT-023` R2.1 산출물(31파일, 397,297 B) ③ `PILOT-024` R2.2 산출물(32파일, 475,631 B) ④ `PILOT-025` R2.3 산출물(30파일, 843,358 B) 중 어느 것도 변경하지 않았습니다 — 각각 재해시·핀 일치(`A-01`·`A-07`·`A-10`).

### 2.4 R2.3·R2.2·R2.1에서 유지되는 것 (변경 0 — Round 6 §17)

- GO 3판정 분리(`CANDIDATE_PRESTART_ALLOWED`·`GO_RELEASE_ALLOWED`·`GO_RECORD_ACCEPTED`)와 `GO_INVARIANTS_VERIFIED` 사후 조건화 (`H-03`)
- 후보 1 dispatch 단일화(S09 단일 지점·S10 후보 1 Running부터·재평가 금지) (`H-03`)
- 자격 범위 그룹 4종·HK Reader 2저장소 읽기 구조, S08 시점 통일, `#27`(`NOT_RUN` 유지) (`H-03`, `H-06`)
- `C1R22-N01`·`C1R22-N03`·`C1R22-N04`·`C1R22-N05` CLOSED 유지(구조 변경 없음, `G-01`), `C1R22-N02` PARTIAL 유지(공통 전이·요청 신원·CP-02 추적 보강으로 직접 연결 부분 해소), `C1R21-N02`·`C1R21-N03` CLOSED 유지, `C1R2-N02`·`N04`·`N06` CLOSED 유지, R2.1 계약 7종 핀 유지(`H-05`)
- N04 의도된 의미 변경: `R4-CE-06` 소비 상태는 `NOT_CONSUMED → UNKNOWN(PRIOR_ATTEMPT_EVIDENCE_CONFLICT)`로 변경되고 `R4-CE-07`은 `CONSUMED_CONFIRMED_BY_ANCHOR` 유지(`G-06`)

## 3. R2.4 검증 결과 요약 (작성자 로컬 읽기 전용, 외부 변경 0회)

- **원본 체크섬**: `r2-4-state-binding-correction/` **29파일 / 664,141 B** 전부 원본 바이트와 동일. 원본 `SHA256SUMS.txt` 자기 제외 **27/27 OK**(제외 규칙: 전체 29파일 − `SHA256SUMS.txt` − 검증 후 생성되는 `evidence/sha256sums-check.txt` = 27); 상위 `SHA256SUMS.txt` **31항목**(제어 2 + 원본 29) 자기 제외, `sha256sum -c` **31/31 OK**.
- **통합 검사기 `verify_r2_4_integrated.py`**(2,412줄, sha256 `da109b2d3046f60fbc9d526c7ccb330769eadf308ca5d464b2b5f99a15746fca`, 156,811 B): **총 56검사 — 56 PASS / 0 FAIL, 양성 52 · 음성 대조 4/4 검출, gate = PASS**(`evidence/verification-result.json`, 로그 `evidence/verification-run.log`). 그룹별: `A_INPUT_INTEGRITY` 10(R2 원본 78파일 재해시 무변경·R2.1 31파일 핀 일치·R2.2 32파일 무변경·R2.3 30파일 무변경·적용 뷰 재계산·905 보존 0/0/0·경계 플래그·민감정보 `PASS_0_HITS`·색인 핀) · `B_N01_STRICT_ATOM` 5 · `C_N02_COMMON_TRANSITION` 8 · `D_N03_REQUEST_BINDING_CP02_TRACE` 5 · `E_N04_CONSUMPTION_STATE_COMMON_V1` 5 · `F_R6_CE_TABLE` 4 · `G_R4_R5_RECHECK` 6 · `H_REGRESSION` 6 · `I_MATRIX_DOC` 3 · `J_NEGATIVE_CONTROL` 4(음성 대조).
- **도달 가능성(정의)**: `NORMAL_PATH_REACHABLE` = 공통 CP-01~05 + CP-06~10 **10단계 완주 ∧ CP-02 입력·판정·출력 핀 완전 ∧ 요청 신원 사슬 일치**이며 개별 최초성 결과의 논리곱이 아니다. `STATIC_STRUCTURE_CHECKS=PASS` · `NORMAL_PATH_REACHABLE=true` · `R6_CE_ALL_PASS=true` · `R5_CE_ALL_PASS=true` · `R4_CE_ALL_PASS=true` → gate PASS. 합성 상태 전이 `{crr_created:1, approval_consumed:1, a1_fixed:1, eol_created:1, candidate1_dispatched:1}`, 실제 외부 부작용(CRR·소비·EOL·제품 dispatch·자동 재소비·자동 재개) 전건 0. 요청 신원 사슬 `HSA_P1_PRE_ASSIGNED = S05_CRR = S06_CRO_CONSUMPTION = S07_A1 = S08_REVALIDATION_TARGET = CRQ-001`, `cp02_evidence_complete=true`.
- **`R6-CE-01~08` 결과**: 정상 모델 수락 **8/8**, 결함 모델(R2.3) 거부 **8/8**, 일치 **8/8** (`evidence/r6-ce-01-08-state-evaluation.json`, `evidence/r6-ce-run.log`, `03-R6-COUNTEREXAMPLES-R2-4.md`).
- **`R5-CE-01~10` R2.4 재평가**: 정상 모델 수락 **10/10**, 결함 모델 거부 **10/10**, 일치 **10/10** (`evidence/r5-ce-01-10-state-evaluation-r2-4.json`). **`R4-CE-01~12` R2.4 재평가**: 일치 **12/12**, 정상 수락 12/12, 결함 모델 거부 12/12 (`evidence/r4-ce-01-12-state-evaluation-r2-4.json`).
- **상태 진실표**: S04 14행 + S08 15행 = **29행, 29/29 일치**(`evidence/entry-state-truth-table-r2-4.json`).
- **R2.3 회귀**: R2.3 산출물 임시 사본에서 `verify_r2_3_integrated.py` 재실행 → **73/73 PASS, 음성 대조 5/5, gate PASS**(`evidence/r2-3-regression-run.json`). **R2.2 회귀**: 임시 사본 재실행 → **53/53 PASS, 음성 대조 9/9, gate PASS**(`evidence/r2-2-regression-run.json`). **R2.1 회귀**: 임시 사본 재실행 → **48/48 PASS, 음성 대조 9/9, gate PASS**(`evidence/r2-1-regression-run.json`).
- **R2 원본·R2.1·R2.2·R2.3 무변경**: R2 원본 78파일 / 3,560,817 B 재해시 78/78 일치; R2.1 31파일 핀 31/31·`SHA256SUMS` 29/29 OK; R2.2 32파일 `SHA256SUMS` 30/30 OK; R2.3 30파일 `SHA256SUMS` 28/28 OK.
- **보존 905 기준선**: **905엔트리 / 44,750,230 B · changed 0 · missing 0 · added 0** = `0/0/0`(`evidence/preservation-905-recheck.json`).
- **부모 캐시 접촉 0·출력 경로**: R2.4 검사기는 과거 검사기(R2.3/R2.2/R2.1)와 부모 산출물을 `tempfile` 임시 사본으로만 읽고 `sys.dont_write_bytecode=True`·`PYTHONDONTWRITEBYTECODE=1`로 실행했다. 부모 경로 쓰기 0, 부모 `__pycache__` 생성 0, 실행 후 부모 파일 수 R2 78 · R2.1 31 · R2.2 32 · R2.3 30, `pycache_dirs=[]`(`evidence/parent-cache-contact-and-output-path.json`). 독립 재현은 반드시 `--out /tmp/...` 등 별도 출력 경로를 사용해야 한다(기본 출력 재실행은 `evidence/verification-result.json`·`SHA256SUMS.txt` 핀을 바꿀 수 있음).
- **민감정보 스캔(작성자 로컬)**: `PASS_0_HITS`; 게시 전 스테이징 사전 스캔도 `PASS_0_HITS`(32파일 / 795,506 B).
- **상태 유지**: `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=false`, `PRE_A=NOT_RUN`, `PRE_A_SATISFIED=0`, `HK_D7=NOT_ISSUED`, `EXECUTION=BLOCKED`, 실제 663건 `NOT_RUN`, `actual_billing_microusd=null`, `additional_charge_ceiling_microusd=0`, `C1=PARTIAL`, `C1_CURRENT_STATE=UNCONFIRMED`.
- **미확인·잔여 위험**: ① R2.4는 **설계·계약·상태 계산 검사만** 했습니다 — 구현 0, 외부 접속 0, 자격 발급 0, 조직·저장소 변경 0, PRE-A 실측 0, 제품 663건 0. ② 연결 경로·요청 신원 사슬(`CRQ-001` 등)·CP-02 핀·소비 상태 입력은 합성 스키마·합성 식별자이며 실제 원장·환경 레코드와의 매핑은 DG-4 구현 단계 과제입니다. ③ 조직 전체(`iaas-approvals`·`iaas-anchors`·HK 계정) 동시 침해는 범위 밖입니다. ④ 실제 공통 저장소·레지스트리 판독 구현체의 스키마 강제, VM-2 환경 재검증·RV-30 실제 관측은 미수행입니다. ⑤ 첫 재dispatch 보수적 차단 정책·`/workspace/c1/`·`ownership_epoch` 초기 1·후보 잔여 360초는 DG-1 HK 결정 사안 유지, `execution_plan_sha256=null/NOT_COMPUTED` 유지. ⑥ **폐쇄 주장은 설계·계약·상태 계산 수준이며 Astra Round 7 독립 검토 전 최종 확정이 아닙니다**.

## 4. 이 게시물의 경계·투명 고지

- **게시**: HK 승인 **#181469**(2026-12-31 23:51:19 KST 카드 답변 ① "R2.4 단일 통합 정정 바로 착수 (4건 + R6-CE-01~08, 완료 시 Pilot-026 자동 게시)")에 따라 `rhk103/DART-`(감사자료 전용 비공개 저장소)에 새 폴더 `iaas-c1-remediation-r2-4-pilot-026/`만 추가하는 **단일 비강제 fast-forward 커밋**. 부모 커밋(git parent) = `535c6a93be52b044387d887929348085901cfe87`(D-03 P2-R15 게시 커밋, 무변경), `parent_iaas_commit` = `71a143a0e9fd72f7d28b0a24a12a8162f258fb21`(`Pilot-025`), `grandparent_reference_commit` = `9ac5245362ec09d0fad278a6a0e15aaa0d070a77`(`Pilot-024`), R2 원본 참조 = `c90dbcafc27fb422e255cb0178a4c62b76d1ba03`(`Pilot-022`). 기존 폴더 수정·삭제 0, 강제 푸시 0, `D-03` 미혼합, `rhk103/dart` 무접촉.
- **구성**: 제어 3파일(`00-CASE-MANIFEST.json`, `01-REVIEW-REQUEST.md`, `SHA256SUMS.txt`) + 원본 29파일(`r2-4-state-binding-correction/`) = **32파일 / 795,506 B**. 아카이브(zip 등) 없음.
- **R2 원본 78파일 · R2.1 산출물 31파일 · R2.2 산출물 32파일 · R2.3 산출물 30파일 미재게시**: `r2_78_files_republished: false`, `r2_1_31_files_republished: false`, `r2_2_32_files_republished: false`, `r2_3_30_files_republished: false`. R2 원본 78파일(3,560,817 B)은 커밋 `c90dbcaf…`의 `iaas-c1-remediation-r2-pilot-022/`를, R2.1 산출물 31파일(397,297 B)은 커밋 `dd2727a0…`의 `iaas-c1-remediation-r2-1-pilot-023/`을, R2.2 산출물 32파일(475,631 B)은 커밋 `9ac52453…`의 `iaas-c1-remediation-r2-2-pilot-024/`를, R2.3 산출물 30파일(843,358 B)은 부모 커밋 `71a143a0…`의 `iaas-c1-remediation-r2-3-pilot-025/`를 그대로 참조합니다. R2.4 패치는 R2.3 적용 뷰 사본(메모리)에만 누적 적용한 **적용 뷰**와 델타이며 R2 원본·R2.1·R2.2·R2.3 산출물은 어떤 패치에도 수정되지 않습니다(재해시·핀 일치).

**투명 고지 (HK 결정·제안값·변경점 — 검토 시 판단 근거로 봐 주세요)**

1. **DG-1 대기**: Round 6 판정에서도 DG-1(설계 확정)은 `CONDITIONAL`입니다. HSA 확장 필드(`bound_run_identity`·`start_authorization_seq`·`prestart_common_repo_ref_snapshot`)의 HK dispatch 수동 동작 포함 채택, 첫 재dispatch 보수적 차단 정책, `S04-G1`·#27 해석 분리, 방안 A, `/workspace/c1/` 제어 루트, ALL_445, 읽기·쓰기 자격 분리, 신규 저장소 2개는 모두 **HK 결정 대상**입니다. R2.4는 이들을 채택·승인으로 선언하지 않으며, 정정본 제출 후 **결정 대기** 상태입니다.
2. **제안값 `/workspace/c1/`**: 신규 C1 코드 루트 **`/workspace/c1/`**은 **미승인 제안값**입니다(HK-D2 경로 레이아웃 승인 대상). `ownership_epoch` 초기 1, 후보 잔여 창 360초도 제안값 그대로입니다.
3. **`execution_plan_sha256 = null` / `EXECUTION_PLAN_SHA256_STATUS=NOT_COMPUTED`**: `execution_plan_id`·`execution_id`는 HK-D7 발급 시 HK가 부여하므로 R2.4에서도 임의 값·digest를 만들지 않았습니다. `candidate_roster_sha256`도 독립 재산출하지 않았습니다.
4. **HSA 기록의 HK 부담**: 소비 시도 1회당 HSA-P1 1건(확장 필드 포함), Phase-2 시작 승인 1건(HSA-P2), 앵커 1건당 RSC 스냅샷 — 모두 HK 기존 수동 commit 흐름에 붙습니다.
5. **검증 성격**: R2.4는 설계·계약·상태 계산 검사만 했습니다. 구현 0, 외부 접속 0, 자격 발급 0, 조직·저장소 변경 0, PRE-A 실측 0, 제품 663건 0. 실제 GitHub raw 원문 재접속이나 외부 대조는 하지 않았고 로컬 R2·R2.1·R2.2·R2.3 원본 폴더(읽기 전용)를 기준으로 했습니다.
6. **원본 고유 인용 유지(투명 고지)**: 동결 원본 `r2-4-state-binding-correction/`의 내부 `case_id`는 작성 당시의 부모 IAAS 케이스(`IAAS-C1-REMEDIATION-DESIGN-PILOT-025`)를 가리키고 `source_round`는 이 정정이 응답하는 직전 회차(Round 6)를 가리킵니다. 원본 안의 `PILOT-025` 언급은 부모 IAAS 케이스 참조이며, 동결 원본은 바이트 그대로 유지했습니다. 이 게시물의 `case_id`는 `IAAS-C1-REMEDIATION-DESIGN-PILOT-026`(round 7), 부모 IAAS 케이스는 `Pilot-025`입니다.
7. **부모 캐시 접촉 이력과 무접촉 재발 방지**: R2.3 제작 당시 R2.2 폴더에 생겼다가 제거된 `__pycache__` 이력(`R2.3-PARENT-CACHE-CONTACT-01`)을 소급 승인 없이 운영 이력으로만 보존합니다. R2.4 검사기는 과거 검사기(R2.3/R2.2/R2.1)와 부모 산출물을 `tempfile` 임시 사본으로만 import·실행하며 `sys.dont_write_bytecode=True`·`PYTHONDONTWRITEBYTECODE=1`을 적용합니다. 실행 중 부모 경로 쓰기 0·부모 `__pycache__` 생성 0을 확인했고(`evidence/parent-cache-contact-and-output-path.json`), 부모 파일 수 R2 78·R2.1 31·R2.2 32·R2.3 30이 그대로입니다. 독립 재현 시 기본 출력 경로로 재실행하면 기존 결과·체크섬 핀이 바뀌므로 반드시 `--out /tmp/r24-result.json` 같은 별도 출력 경로를 써 주세요.
8. **체크섬 제외 규칙**: R2.4 원본 `SHA256SUMS.txt`는 전체 29파일 − `SHA256SUMS.txt` − `evidence/sha256sums-check.txt` = **27항목**(자기 제외, 비순환, 27/27 OK). 상위 `SHA256SUMS.txt`는 **31항목** = 제어 2파일 + 원본 29파일이며 자기 자신을 제외합니다.
9. **원본 경로 문자열**: 원본 문서 안의 샌드박스 경로 문자열(`/workspace/...`)과 `iaas-interop/inbox/...` 인용 경로는 기존 Pilot-001~025와 동일하게 원본 그대로 게시·고지합니다. 개인정보·시크릿·VM IP·전화·이메일은 0건(`PASS_0_HITS`)입니다.
10. **의도된 의미 변경 고지**: N04 정정으로 `R4-CE-06`의 소비 상태는 `NOT_CONSUMED`에서 `UNKNOWN(PRIOR_ATTEMPT_EVIDENCE_CONFLICT)`로 변경됐고 `R4-CE-07`은 `CONSUMED_CONFIRMED_BY_ANCHOR`를 유지합니다(`G-06`). 사전 소비 상태를 직접 주입하는 단위시험은 `PRECONSUMED_FIXTURE_UNIT_TEST`로 표기하며 연결 경로 증거로 계상하지 않습니다(`F-04`).
11. **공개 저장소**: 인터넷 누구나 볼 수 있고 Git 이력은 영구 보존됩니다. **최종 승인권자**: HK 단독. 이 패키지는 승인 기록·환경 지정서·실행 권한이 아니며 어떤 권한도 부여하지 않습니다(`approval_issued=false`).

## 회신 형식 (요청) — 맨 마지막 요약 JSON 블록

**상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `round: 7`, `approval_issued: false`)를 붙여 달라.**

구체적으로:

1. **본문 = 상세 기술 검토 보고서**: 회신 첫머리부터 사람이 읽는 상세 보고서를 작성해 주세요. ① 전체 판정과 근거, ② `C1R23-N01~C1R23-N04` 4건별 R2.4 보완 검토 결과와 근거(문서·행·수치·해시 핀), ③ `R2.4-MR-01~R2.4-MR-04` 각 자료의 확인 결과, ④ `R6-CE-01~08` 결과와 `R4-CE-01~12`·`R5-CE-01~10` R2.4 재평가·음성 대조 검토, ⑤ `DG-1~DG-6` 결정 게이트 R2.4 재검토(특히 DG-1 대기·제안값·`execution_plan_sha256=null`), ⑥ 누적 적용 순서(PILOT-022 → PILOT-023 → PILOT-024 → PILOT-025 → PILOT-026)·적용 뷰 정합성과 R2.3/R2.2/R2.1 회귀, 부모 캐시 접촉 이력·무접촉 확인, 신규 결함·잔여 위험·경계 표기 검토, ⑦ 권고 조치(`recommended_disposition`)를 **생략·요약 없이 전부** 적어 주세요.
2. **맨 마지막 = 기계 검증용 요약 JSON 블록 하나**: 상세 보고서 본문이 끝난 뒤, 문서의 **맨 마지막**에 ```` ```json ... ``` ```` 코드 블록 **하나**를 두고 그 안에 아래 형식의 JSON 객체 **하나**를 넣어 주세요.

요약 JSON 필수 필드(`IAAS-ASTRA-REPLY-V1`):

- `transport_version`: `"IAAS-ASTRA-REPLY-V1"`
- `case_id`: `"IAAS-C1-REMEDIATION-DESIGN-PILOT-026"`
- `in_reply_to`: `"IAAS-C1-REMEDIATION-DESIGN-01"` (동일 스레드 원 작업 단위)
- `reply_to_message_id`: `"MSG-c7e3a96f82d0ac6b5d353024aa7faab1"` (`00-CASE-MANIFEST.json`의 `message_id` 값)
- `round`: `7`
- `auditor`: `"ASTRA"`
- `manifest_sha256`: `00-CASE-MANIFEST.json` **파일 바이트 그대로**의 SHA-256 (64자리 소문자 hex)
- `verdict`: `"PASS"`(R2.4가 요구를 충족하고 중대한 결함 없음) / `"CONDITIONAL"`(조건·수정 권고 있음) / `"FAIL"`(중대 결함·구조 오류로 추가 수정 필요) / `"BLOCK"`(파일을 읽지 못함)
- `rationale`: 전체 판정 이유 1문장 이상
- `finding_disposition_review`: 객체 하나에 `C1R23-N01`~`C1R23-N04` **4개 키**. 각 값: `{"disposition": "CLOSED|PARTIAL|OPEN|NOT_VERIFIED", "summary": "판정 요약", "evidence_ref": "확인한 파일·행·수치"}`
- `r2_4_mr_review`: 객체 하나에 `R2.4-MR-01`~`R2.4-MR-04` **4개 키**. 각 값: `{"disposition": "ACCEPTED|PARTIAL|MISSING", "summary": "...", "evidence_ref": "..."}`
- `decision_gate_review`: 객체 하나에 `DG-1`~`DG-6` **6개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}`
- `focus_reviews`: 객체 하나에 아래 **12개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}` — 키: `c1r23_n01_strict_eligibility_atom_type_review`, `c1r23_n02_common_transition_failure_branch_parity_review`, `c1r23_n03_request_identity_chain_and_cp02_trace_review`, `c1r23_n04_consumption_state_common_decision_table_review`, `r6_ce_01_08_state_evaluation_review`, `r4_ce_01_12_and_r5_ce_01_10_recheck_and_negative_controls_review`, `cumulative_application_order_and_applied_views_review`, `r2_3_r2_2_r2_1_regression_and_closed_preservation_review`, `r2_originals_r2_1_r2_2_r2_3_non_republished_reference_review`, `preservation_905_and_boundary_review`, `parent_cache_zero_touch_and_output_path_review`, `internal_consistency_and_hash_pin_review`
- `artifacts_verified`: 읽고 확인한 파일의 `{"artifact_id", "sha256"}` 목록 — 값은 `00-CASE-MANIFEST.json`의 `files[]` 사용(예: `REQUEST` = 이 문서, `r2-4-state-binding-correction/00-R2-4-CHANGELOG.md`, `r2-4-state-binding-correction/contracts/c1-r2-4-strict-eligibility-atom-contract.json` 등). 최소한 `REQUEST`와 R2.4 변경 정본을 포함해 주세요.
- `findings`: 신규로 발견한 사항 배열(없으면 `[]`). 각 원소: `{"id", "severity": "Critical|High|Medium|Low|Info", "summary", "evidence_ref"(선택), "status": "OPEN|CLOSED|PARTIAL|NOT_VERIFIED"}`
- `additional_material_requests`: 추가 자료 요청 배열(없으면 `[]`). 각 원소: `{"request_id", "paths", "reason"}`
- `approval_issued`: **항상 `false`** — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `issued_at_utc`: 회신 시각 UTC (예: `2027-01-01T00:30:00Z`)
- (권장, 선택) `recommended_disposition`, `verification_scope`, `handover`

요약 JSON 골격(값은 직접 확인해서 채웁니다):

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-C1-REMEDIATION-DESIGN-PILOT-026",
  "in_reply_to": "IAAS-C1-REMEDIATION-DESIGN-01",
  "reply_to_message_id": "MSG-c7e3a96f82d0ac6b5d353024aa7faab1",
  "round": 7,
  "auditor": "ASTRA",
  "manifest_sha256": "<00-CASE-MANIFEST.json 바이트의 SHA-256>",
  "verdict": "CONDITIONAL",
  "rationale": "...",
  "finding_disposition_review": {
    "C1R23-N01": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R23-N02": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R23-N03": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R23-N04": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."}
  },
  "r2_4_mr_review": {
    "R2.4-MR-01": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "R2.4-MR-02": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "R2.4-MR-03": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "R2.4-MR-04": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."}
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
    "c1r23_n01_strict_eligibility_atom_type_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "c1r23_n02_common_transition_failure_branch_parity_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "c1r23_n03_request_identity_chain_and_cp02_trace_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "c1r23_n04_consumption_state_common_decision_table_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "r6_ce_01_08_state_evaluation_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "r4_ce_01_12_and_r5_ce_01_10_recheck_and_negative_controls_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "cumulative_application_order_and_applied_views_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "r2_3_r2_2_r2_1_regression_and_closed_preservation_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "r2_originals_r2_1_r2_2_r2_3_non_republished_reference_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "preservation_905_and_boundary_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "parent_cache_zero_touch_and_output_path_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "internal_consistency_and_hash_pin_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  },
  "artifacts_verified": [
    {"artifact_id": "REQUEST", "sha256": "<01-REVIEW-REQUEST.md의 sha256>"},
    {"artifact_id": "r2-4-state-binding-correction/00-R2-4-CHANGELOG.md", "sha256": "<해당 파일 sha256>"},
    {"artifact_id": "r2-4-state-binding-correction/contracts/c1-r2-4-strict-eligibility-atom-contract.json", "sha256": "<해당 파일 sha256>"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2027-01-01T00:30:00Z"
}
```
