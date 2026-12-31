# 01 — IAAS C1 소비 격리·증거 무결성 정정 R2.5 (`IAAS-C1-REMEDIATION-DESIGN-01-R2.5`) 독립 기술 검토 요청서 (`IAAS-C1-REMEDIATION-DESIGN-PILOT-027`)

- 케이스 ID: `IAAS-C1-REMEDIATION-DESIGN-PILOT-027` · 파일럿 ID: `IAAS-C1-REMEDIATION-DESIGN-PILOT-027` · 작업 단위: `IAAS-C1-REMEDIATION-DESIGN-01-R2.5` — **C1 소비 격리·증거 무결성 정정 R2.5 제한적 정정본(38파일, 821,505 B)** 독립 검토 의견 요청
- 검토 단계: **C1 보완형 설계 스레드(`c1-remediation-design-01`) round 8** — Round 7 최종 판정(`IAAS-C1-REMEDIATION-DESIGN-R2-4-PILOT-026-R7`, `FAIL · RETURN_FOR_NARROW_POST_CONSUMPTION_AND_EVIDENCE_INTEGRITY_CORRECTION_R2_5`)에 대한 **R2.5 단일 제한적 정정 응답**입니다. `IAAS-BRIDGE-01`(Round 10 `PASS`), `READINESS-01`(종결), `EL-R1`(종결), `D-03`과 별개입니다.
- 직전 제출(부모 IAAS 케이스): `IAAS-C1-REMEDIATION-DESIGN-PILOT-026` — 게시 커밋 **`9f3606bb15c1fc4ef406613a30861dc29eab272f`** (`iaas-c1-remediation-r2-4-pilot-026/`, 32파일 = R2.4 산출물 29파일 664,141 B + 제어 3파일) · `message_id` `MSG-c7e3a96f82d0ac6b5d353024aa7faab1` — **무변경, 재게시하지 않음**.
- 손자 부모 참조(그랜드페어런트): `IAAS-C1-REMEDIATION-DESIGN-PILOT-025` — 게시 커밋 **`71a143a0e9fd72f7d28b0a24a12a8162f258fb21`** (`iaas-c1-remediation-r2-3-pilot-025/`, 33파일 = R2.3 산출물 30파일 843,358 B + 제어 3파일) — **무변경, 재게시하지 않음**.
- 그레이트그랜드페어런트: `IAAS-C1-REMEDIATION-DESIGN-PILOT-024` — 게시 커밋 **`9ac5245362ec09d0fad278a6a0e15aaa0d070a77`** (`iaas-c1-remediation-r2-2-pilot-024/`, 35파일 = R2.2 산출물 32파일 475,631 B + 제어 3파일) — **무변경, 재게시하지 않음**.
- `PILOT-023`(`IAAS-C1-REMEDIATION-DESIGN-PILOT-023`) — 게시 커밋 **`dd2727a04ec8ebb019f2fa4669d8a769edbb12c8`** (`iaas-c1-remediation-r2-1-pilot-023/`, 34파일 = R2.1 산출물 31파일 397,297 B + 제어 3파일) — **무변경, 재게시하지 않음**.
- 원본 참조(최초 R2): `IAAS-C1-REMEDIATION-DESIGN-PILOT-022` — 게시 커밋 **`c90dbcafc27fb422e255cb0178a4c62b76d1ba03`** (`iaas-c1-remediation-r2-pilot-022/`, 81파일 = R2 원본 78파일 3,560,817 B + 제어 3파일) — **무변경, 재게시하지 않음**.
- **R2 원본 78파일, R2.1 산출물 31파일, R2.2 산출물 32파일, R2.3 산출물 30파일, R2.4 산출물 29파일은 이번 게시물에 재게시하지 않습니다(`r2_78_files_republished: false`, `r2_1_31_files_republished: false`, `r2_2_32_files_republished: false`, `r2_3_30_files_republished: false`, `r2_4_29_files_republished: false`).** 각각 커밋 `c90dbcaf…`(`PILOT-022`), `dd2727a0…`(`PILOT-023`), `9ac52453…`(`PILOT-024`), 부모 IAAS 커밋 `71a143a0…`(`PILOT-025`), 부모 IAAS 커밋 `9f3606bb…`(`PILOT-026`, R2.4)로 그대로 참조합니다.
- 회신 대상: Astra Round 7 보고서(`IAAS-C1-REMEDIATION-DESIGN-R2-4-PILOT-026-R7`, `reply-raw.txt` 2,483줄, 117,042 B, sha256 `5270625ff311591f66aceee678b4a33e241688eba667e399f722266e4284c6a8`, Handover v14.18, 검토 기준 시각 2027-01-01 00:16:26 KST) — 판정 `FAIL`, **Round 6 기존 지적 `C1R23-N01~N04`: CLOSED 3(`C1R23-N01`·`C1R23-N03`·`C1R23-N04`) / PARTIAL 1(`C1R23-N02`) / OPEN 0**, **신규 5건 `C1R24-N01~N05` — Critical 0 / High 2 / Medium 3**, `R2.4-MR-01~04` ACCEPTED 2 / PARTIAL 2, 권고 처분 `RETURN_FOR_NARROW_POST_CONSUMPTION_AND_EVIDENCE_INTEGRITY_CORRECTION_R2_5` · 권고 다음 작업 단위 `IAAS-C1-REMEDIATION-DESIGN-01-R2.5`, 필수 반례 `R7-CE-01~07`, 자료 요청 `R2.5-MR-01~04`
- 기준선: `IAAS-BRIDGE-01-R8.1-PILOT-019` Round 10 `PASS`(합성·정적, 커밋 `5773d6b64f75a1cf2f495031ee9e2eba99127dab`) · `C1 = PARTIAL` · `C1_CURRENT_STATE = UNCONFIRMED` · `C2`(자택 PC/WSL) 제외(2026-12-29 HK 결정) · `C3` 미검토 · `D-03` 완전 분리
- 최종 승인자: `HK`(단독) · **`approval_issued: false`** · **`REAL_EXECUTION_LAYER_READY=false`** · **`PRE_A=NOT_RUN`** · **`HK_D7=NOT_ISSUED`** · **`EXECUTION=BLOCKED`** · **실제 제품 663건 `NOT_RUN`** · **`d03_isolated: true`** · **`d03_mixed: false`** · **`iaas_only: true`** · **`execution_count: 0`** · **`real_regression_663_executed: 0`** · `additional_charge_ceiling_microusd: 0` · `actual_billing_microusd: null` · **폐쇄 주장 수준: "설계·계약·상태 계산 수준이며 Astra Round 8 독립 검토 전 최종 확정 아님"**
- 생성: 2026-12-31T16:31:17Z · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 중계: `HK`
- `message_id`: `MSG-08fd9b4fde9149844dc6b40b5786b3de` (`00-CASE-MANIFEST.json`의 `message_id`와 동일)
- 이 폴더의 `r2-5-consumption-isolation/` **38파일**은 `/workspace/downloads/iaas-c1-r2-5-consumption-isolation-20270101/` 원본 **바이트 그대로**입니다(원본 `SHA256SUMS.txt` 자기 제외 **36/36 OK** — R2-B 체크섬 제외 규칙과 동일하게 `SHA256SUMS.txt`와 검증 후 생성된 `evidence/sha256sums-check.txt`를 제외한 36항목). 상위 `SHA256SUMS.txt`는 40항목 = 제어 2파일 + 원본 38파일, 자기 제외·비순환입니다. 승인 발급은 하지 않으며, **검토 의견만** 회신해 주세요.
- 이 게시물은 **IAAS 전용**입니다(`D-03` 감사 폴더·산출물과 무관·미혼합, `d03_isolated: true`, `d03_mixed: false`).
- 이 폴더를 추가하는 커밋의 부모(git parent)는 **`9f3606bb15c1fc4ef406613a30861dc29eab272f`**(현재 `main` HEAD = `IAAS Pilot-026` 게시 커밋, `parent_commit`, 무변경)이고, `parent_iaas_commit`도 **`9f3606bb15c1fc4ef406613a30861dc29eab272f`**(`IAAS Pilot-026`)입니다. 이번 커밋은 새 폴더 `iaas-c1-remediation-r2-5-pilot-027/`만 추가하고 기존 `iaas-*`·`d03-*` 폴더들은 수정·삭제하지 않습니다.
- **링크는 커밋 고정 `raw` URL만 사용합니다**(일반 `github.com` 폴더 화면(`tree`) 링크는 쓰지 않습니다).

## 0. 목적과 회신 요청 (요약)

1. Astra Round 7가 지적한 **신규 5건 `C1R24-N01~N05` (Critical 0 · High 2 · Medium 3)** 을 하나의 R2.5 제한적 소비 격리·증거 무결성 정정본으로 정리했습니다. Round 7 §18·§19가 요청한 대로 **R2 원본 78파일, R2.1 산출물 31파일, R2.2 산출물 32파일, R2.3 산출물 30파일, R2.4 산출물 29파일을 반복 제출하지 않고**, 5건과 직접 관련된 R2.5 계약 4종 + 색인(`contracts/`)·픽스처 1종(`fixtures/`)·R7-CE/R6-CE/R4-CE/R5-CE 평가와 회귀·격리·보존 증거(`evidence/`)·통합 검사기(`verify_r2_5_integrated.py`)·유효 산출물 대응표(`02-VALID-ARTIFACT-MAP.md`)만 제출합니다. 변경점과 직접 관련된 반례(`R7-CE-01~07`)와 `R6-CE-01~08`·`R5-CE-01~10`·`R4-CE-01~12` 재평가만 독립 검토해 주세요.
2. **기존 종결 항목은 재개하지 않습니다**: Round 7에서 `CLOSED`로 판정된 `C1R23-N01`·`C1R23-N03`·`C1R23-N04`, Round 6 `CLOSED`(`C1R22-N01`·`C1R22-N03`·`C1R22-N04`·`C1R22-N05`), R2.2 `CLOSED`(`C1R21-N02`·`C1R21-N03`), R2.1 `CLOSED`(`C1R2-N02`·`N04`·`N06`), 이전 `CLOSED` 항목(`C1R1-N02`·`N04`·`N05`·`N06`·`N08`·`N09`, `C1D-N01`·`N04`·`N09`·`N12`·`N14`·`N15`·`N16`·`N17`·`N18`), 그리고 `BRIDGE-01 R8.1`·`READINESS-01`·`EL-R1`은 재개가 필요 없습니다. Round 7에서 `PARTIAL`로 남은 `C1R23-N02`와 Round 6 `PARTIAL`(`C1R22-N02`), R2.2 `PARTIAL`(`C1R21-N01`·`C1R21-N04`), R2.1 `PARTIAL`(`C1R2-N01`·`N03`·`N05`)은 이번 신규 5건(`C1R24-N01`~`N05`와 직접 연결)과 직접 관련된 부분만 다루었습니다. Round 7 §18.2의 **변경 금지·유지 사항** — GO 3판정(`CANDIDATE_PRESTART_ALLOWED`·`GO_RELEASE_ALLOWED`·`GO_RECORD_ACCEPTED`) 분리, 후보 1 dispatch 단일화(S09 단일 지점·S10 재평가 금지), GO 사후 8불변조건, 명시적 자격 범위 그룹, S06 소비 → S07 A1 → S08 VM-2 재검증 원칙, 승인 재사용 금지, 미확인 상태 자동 재개 금지, HK 통제 저장소의 기계 쓰기 금지 — 은 **변경하지 않았습니다**(검사 `H-03`, `H-05`, `H-06`).
3. R2.5의 핵심 정정을 중점 확인해 주세요:
   - **`C1R24-N01` (High) — 소비 확정 이후 실패 상태 보존**: 접두 실패 결과를 **실제 합성 전이 카운터 + 공통 소비 상태 결정표(`derive_consumption_state_r2_4`)** 에서 도출(`derive_prefix_consumption_outcome`)합니다. CP-05 A1 결합 실패 → `consumption_outcome=CONSUMED_CONFIRMED_ANCHOR_NOT_FIXED`, `consumption_state=CONSUMED_CONFIRMED`, `consumption_preserved=true`, qualifier `ANCHOR_NOT_FIXED_AFTER_CONSUMPTION`·`BLOCKED_CONSUMPTION_PRESERVED`·`APPROVAL_REUSE_FORBIDDEN`, `blocked=true`, `auto_reconsume=0`, `auto_resume=0`. CP-04 결합 실패 → `CRR_CREATED_CONSUMPTION_NOT_CONFIRMED`(공통 결정표 `UNKNOWN`/`PARTIAL_CONSUMPTION_EVIDENCE`). CP-01~03 → `BEFORE_CONSUMPTION`. 계약 `contracts/c1-r2-5-post-consumption-failure-contract.json`(R2.5_POST_CONSUMPTION_V1)이 R2.4 공통 전이 계약의 `request_identity_mismatch` 단일 행을 CP-04 행과 CP-05 행으로 분리 대체합니다(동결 원문 무수정, `amends.*.originals_modified=false`).
   - **`C1R24-N02` (High) — 모든 생성 출력의 `--output-root` 격리**: 모든 생성 파일을 `--output-root` 아래에만 기록(`out_path()` 단일 쓰기 헬퍼, 벗어나면 예외). `--output-root`가 동결 입력과 같거나 내부·상위이거나 패키지 비-증거 경로이면 **실행 전 exit 2(`OUTPUT_ROOT_REJECTED`)**. `sys.addaudithook`으로 모든 쓰기 이벤트를 기록해 허용 밖 쓰기 0을 실측하고, 실행 전·후 동결 입력 7개 루트 전체 매니페스트를 대조합니다. 패키지 임시 사본 + 외부 출력 루트에서 전체 검사 재실행(재현 역할)으로 격리를 재현 검증합니다. 계약 `contracts/c1-r2-5-output-path-isolation-contract.json`(R2.5_OUTPUT_ISOLATION_V1).
   - **`C1R24-N03` (Medium) — 분기별 공통 접두 1회 실행·상태 인계·차단 계산 파생**: `run_connected_failure_branch`가 접두를 **분기당 정확히 1회** 실행(`PREFIX_CALL_COUNTER` 실측)하고 `state_after_cp05`를 `run_connected_normal_path_r2_5(ctx, prefix=prefix)`에 직접 인계합니다(정상 후속 접두 호출 0, `HANDED_OFF_FROM_BRANCH_PREFIX`). `cp05_output_state_pin == cp06_input_state_pin` 확인. `blocked`는 `COMPUTED_NORMAL_PATH(all_pass, DISPATCH_ELIGIBLE)` / `COMPUTED_DISPATCH_ELIGIBILITY(...)` / `COMPUTED_S08_ENTRY_STATE(decision)`에서 파생합니다. 계약 `contracts/c1-r2-5-branch-parity-and-negative-control-contract.json`(R2.5_BRANCH_PARITY_NEGATIVE_CONTROL_V1).
   - **`C1R24-N04` (Medium) — 결함 모델 거부의 관측 계산**: `judge_defect_model_rejection(observation, expected_defect)`가 **실제 R2.3 `consume_to_s07` 호출 관측**(step id·CP-02 부재·전이 1/1/1/0/0)과 신규 공통 경로의 동일 실패 입력 차단(CP-02·전이 0)을 기대 결함 서명과 대조해 계산합니다. 미재현 시 `NOT_REPRODUCED`·`defect_model_rejected=false`. R7-CE-05 대조 입력(최초 진입 실패)에서 같은 판정 함수가 `NOT_REPRODUCED`를 반환함을 확인했습니다. 계약은 `contracts/c1-r2-5-branch-parity-and-negative-control-contract.json`의 `defect_model_rule`입니다.
   - **`C1R24-N05` (Medium) — 보존 관리 범위 추가 경로 실측**: `measure_preservation_scope()`가 기준선 905 엔트리의 상위 2경로 요소로 도출한 **관리 루트 39개** 아래 현재 파일 전부를 `os.walk`로 열거해 기준선 경로 집합과의 차집합을 `added`/`added_paths`로 기록합니다(`added_status=MEASURED`, `added=0`). 관리 엔트리 수(905)·고유 경로 수·중복 수를 각각 계산합니다. 측정 범위 미정의는 `added=null`·`added_status=NOT_MEASURED`·`changed_missing_added=0/0/NOT_MEASURED`(0 하드코딩 금지). 계약 `contracts/c1-r2-5-preservation-management-scope-contract.json`(R2.5_PRESERVATION_SCOPE_V1).
4. **누적 적용 순서(명시)**: ① `PILOT-022` 원본(R2 원본 78파일, 커밋 `c90dbcafc27fb422e255cb0178a4c62b76d1ba03` — 무변경 참조) → ② `PILOT-023` 유효 정정(R2.1 `PATCH-01~07` 적용 뷰 31파일, 커밋 `dd2727a04ec8ebb019f2fa4669d8a769edbb12c8` — 무변경 베이스) → ③ `PILOT-024` 유효 정정(R2.2 `PATCH-R2-2-01~03` 누적 적용 뷰 32파일, 커밋 `9ac5245362ec09d0fad278a6a0e15aaa0d070a77` — 무변경 베이스) → ④ `PILOT-025` 유효 정정(R2.3 `PATCH-R2-3-01` 누적 적용 뷰 30파일, 커밋 `71a143a0e9fd72f7d28b0a24a12a8162f258fb21` — 무변경 베이스, 적용 뷰 `be89bf9ef9ce80f306ddda83b4ed22804bd4711265823b926ec44f44a7303fed` 25,157 B) → ⑤ `PILOT-026` 유효 정정(R2.4 `PATCH-R2-4-01` 누적 적용 뷰 32파일, 커밋 `9f3606bb15c1fc4ef406613a30861dc29eab272f` — 무변경 베이스, 적용 뷰 `b67084d046060568413d78e1430956d87d63f068b517b34ba4c4a1266983b5bb` 26,595 B) → ⑥ **`PILOT-027` R2.5 추가 정정: 적용 뷰 패치 없음(`r2_5_changes_applied_view=false`)** — R2.5는 계약 amend 4종과 검사기 재작성으로 R2.4 적용 뷰(`b67084d0…`, 26,595 B)와 R2.1 적용 뷰 7종·R2.2 누적 적용 뷰 3종·R2.3 누적 적용 뷰 1종을 **재계산 대조만** 하며 변경하지 않습니다(`A-07`, `A-09`, `A-10`). R2.5 `post-consumption-failure-contract`가 R2.4 공통 전이 계약 `d61a1e5c…`의 `failure_branches_r2_4[branch=request_identity_mismatch]` 행을 CP-04·CP-05 두 행으로 분리 대체하고, R2.4 공통 소비 상태 계약 `75ff13b7…`의 결정표 7행은 유지한 채 적용 범위를 접두 실패 결과까지 확장합니다. 동결 원문은 어떤 파일도 수정하지 않았습니다.
5. R2.5가 각 신규 결함의 종결 조건을 실제로 충족하는지, 트랙 간 정합성, 소비 경계·출력 격리·분기 동등성·음성 대조·보존 범위의 정합성, 설계에 숨은 전제·신규 결함·회귀 위험이 없는지 **원문 문서·수치·해시 핀 기준으로** 독립 검토해 주세요. 각 결함 `C1R24-N01~C1R24-N05`는 `CLOSED`/`PARTIAL`/`OPEN`/`NOT_VERIFIED` 중 하나로, 추가 자료 요청 `R2.5-MR-01~R2.5-MR-04` 각각은 `ACCEPTED`/`PARTIAL`/`MISSING` 중 하나로 판정해 주세요.
6. **회신 형식**: 기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `round: 8`, `approval_issued: false`)를 붙여 달라. 요약 JSON 블록에는 `finding_disposition_review`(`C1R24-N01~N05` 5키), `r2_5_mr_review`(`R2.5-MR-01~04` 4키), `decision_gate_review`(DG-1~DG-6), `focus_reviews`(12개 핵심 검토 항목)를 포함해 주세요. 전체 형식은 이 문서 맨 끝 **「회신 형식 (요청)」** 절에 있습니다.
7. **GitHub 본문 접근 차단 시**: 이 문서나 하위 폴더 문서를 GitHub raw URL로 읽지 못하는 상황이면(`BLOCK`), HK가 게시본 41파일 전체(원본 38파일 + 제어 3파일)를 별도 원문 묶음으로 전달할 수 있습니다. GitHub 접근이 가능하면 이 문서의 커밋 고정 raw URL을 기준으로 검토해 주세요. R2.4 산출물 29파일은 부모 커밋 `9f3606bb15c1fc4ef406613a30861dc29eab272f`의 `iaas-c1-remediation-r2-4-pilot-026/`에서, R2.3 산출물 30파일은 부모 커밋 `71a143a0e9fd72f7d28b0a24a12a8162f258fb21`의 `iaas-c1-remediation-r2-3-pilot-025/`에서, R2.2 산출물 32파일은 커밋 `9ac5245362ec09d0fad278a6a0e15aaa0d070a77`의 `iaas-c1-remediation-r2-2-pilot-024/`에서, R2.1 산출물 31파일은 커밋 `dd2727a04ec8ebb019f2fa4669d8a769edbb12c8`의 `iaas-c1-remediation-r2-1-pilot-023/`에서, R2 원본 78파일은 커밋 `c90dbcafc27fb422e255cb0178a4c62b76d1ba03`의 `iaas-c1-remediation-r2-pilot-022/`에서 같은 방식으로 읽을 수 있습니다.

이 요청은 **독립 기술 검토 의견 수집**용입니다. 승인 발급, 실제 제품 663건 실행, 운영 권한 확대, 게이트 상태 승격, 조직·저장소 설정 변경, 신규 자격 발급은 요청 범위가 아닙니다. 이 설계 패키지는 **승인 기록·환경 지정서·실행 권한이 아니며**, 실제 제품 `663건`은 `NOT_RUN`(실행 0회), `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=false`, `PRE_A=NOT_RUN`, `HK_D7=NOT_ISSUED`, `EXECUTION=BLOCKED` 상태를 유지합니다.

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 HK가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다. `00-CASE-MANIFEST.json`의 `files[]`에도 파일별 `raw_url`과 `sha256`이 들어 있습니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-CASE-MANIFEST.json` (매니페스트) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-5-pilot-027/00-CASE-MANIFEST.json` |
| `01-REVIEW-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-5-pilot-027/01-REVIEW-REQUEST.md` |
| `SHA256SUMS.txt` (상위 체크섬, 40항목 = 제어 2 + 원본 38, 자기 제외·비순환) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-5-pilot-027/SHA256SUMS.txt` |

### 1.2 `r2-5-consumption-isolation/` — R2.5 제한적 소비 격리·증거 무결성 정정 원본 38파일 (821,505 B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-5-pilot-027/r2-5-consumption-isolation/<경로>`

| 파일 (`r2-5-consumption-isolation/<경로>`) | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `00-R2-5-CHANGELOG.md` | 10,808 | `06d91275a2b819b1dca78add2fa1f050bd1bed063f65854567b140923842bcf8` | R2.5 변경 정본(지적 매핑·정정 요점·변경 파일·검사기 실행·검증 결과·유지 사항·잔여 한계·경계) |
| `01-FINDINGS-CLOSURE-MATRIX.json` | 6,375 | `388c5c7ca0e18c61c5b50362d62110f101ae55995fe3c4a4064de531b1cea0c9` | C1R24-N01~N05 폐쇄 매트릭스(변경 파일·검사 ID·증거·유지 CLOSED 검사 ID) |
| `02-VALID-ARTIFACT-MAP.md` | 4,734 | `90374937e166b1f3b8eded603a6f7440159d3df8b14dac7a7e0e82dc39a7c94b` | R2.5 유효 검사기·계약·fixture·입력 대응표(sha256 핀 포함), R2.5-MR-01~04 대응, 재현 방법 |
| `03-R7-COUNTEREXAMPLES-R2-5.md` | 6,878 | `a563832426f972fae2c2d659f4213a47009ecec2234a1d055d1c696486c5d0a2` | R7-CE-01~07 결과 표 + 부작용 경계 진리표 + R2.4 정적 결함 서명 |
| `SHA256SUMS.txt` | 3,846 | `27797e35c45136e7c006db66133e33f6ef7ac39992aedbcdbee90aaa89faf6a7` | R2.5 원본 체크섬 목록 (자기 제외 36항목, 36/36 OK; evidence/sha256sums-check.txt 제외; 원본 그대로) |
| `contracts/c1-r2-5-branch-parity-and-negative-control-contract.json` | 4,695 | `344dbd44b1a28fa2094e845ec937094d24766dd664dbde90b64b5257113166e3` | R2.5 정본 계약 N03·N04 (R2.5_BRANCH_PARITY_NEGATIVE_CONTROL_V1) — 접두 1회 실행·CP-05 상태 인계 핀·blocked 계산 파생·결함 모델 관측 판정 |
| `contracts/c1-r2-5-contract-index.json` | 1,069 | `e2fd06308d836073c28777256ff7761414e6def66b348b01abd76006212fc28b` | R2.5 계약 4종·fixture sha256/bytes 색인 |
| `contracts/c1-r2-5-output-path-isolation-contract.json` | 6,578 | `0ab57de0fb970a176319cb2e56a98e8b908e63ac2cb987f02abf07106e703caf` | R2.5 정본 계약 N02 (R2.5_OUTPUT_ISOLATION_V1) — --output-root 단일 쓰기·거부 규칙·감사 훅·동결 입력 7루트 원본 보호·재현 경계 |
| `contracts/c1-r2-5-post-consumption-failure-contract.json` | 10,620 | `9109a53256a4b424bc0facbda4f9745a6aad1dba900f53128ee3407dd7d38d05` | R2.5 정본 계약 N01 (R2.5_POST_CONSUMPTION_V1) — 접두 실패 결과 4행·부작용 경계 진리표 8행·R2.4 공통 전이 계약 request_identity_mismatch 행 분리 대체 |
| `contracts/c1-r2-5-preservation-management-scope-contract.json` | 4,530 | `c05fe5a36640bdf09ad5e57f9cea9a80e6c98a16bc10b60becc12e02d8acf1e1` | R2.5 정본 계약 N05 (R2.5_PRESERVATION_SCOPE_V1) — 관리 루트 39개 도출·실측 열거·NOT_MEASURED 규칙 |
| `evidence/applied-views-r2-5.json` | 6,476 | `434f5ce1b6287b39991927e6795135e8b338f4335f0211fe055cfff7589f4365` | R2.1 적용 뷰 7종·R2.2 누적 적용 뷰 3종·R2.3 누적 적용 뷰 1종·R2.4 누적 적용 뷰 1종 재계산 대조(R2.5 적용 뷰 변경 없음, r2_5_changes_applied_view=false) |
| `evidence/branch-parity-evaluation-r2-5.json` | 2,934 | `3b6c44be77822221c1401a899776b63803704ebda44b7340392dd5592f7dc2f1` | 정상·실행 신원 불일치·환경 재검증 실패 3분기 접두 호출 1회·CP-05 상태 인계 핀·blocked 계산 파생 (R7-CE-04) |
| `evidence/connected-path-transition-log-r2-5.json` | 14,633 | `ef17c3804cf9a91a5c494a335be86008ee3ded8267fe36a2a46aca259ff78615` | S04→S09 연결 합성 경로 CP-01~CP-10 전이 로그(접두 1회·cp05/cp06 핀 일치·합성 전이 각 1·실제 외부 부작용 0) |
| `evidence/entry-state-truth-table-r2-5.json` | 12,148 | `96b9ed2fa1386ecb0a759821de359413be7a8d1ee477123a0953b2a6bac2a4a3` | R2.5 상태 진실표 S04 14행 + S08 15행 = 29행(29/29 일치) |
| `evidence/failure-branch-evaluation-r2-5.json` | 17,304 | `5c1f668e60fac07c657d5ea79737e4ae1c853ad6bd7212080e3f05f06e4e38c3` | 실패 분기 평가(es04_fail_at_cp02·cp04_binding_request_mismatch·cp05_a1_request_mismatch·s08_normal·s08_run_identity_mismatch·s08_revalidation_fail) — 소비 보존·blocked 파생 |
| `evidence/negative-control-evaluation-r2-5.json` | 2,651 | `01b8df711f44734b93f6983fd06ef6d4d4ad745047105a5a7e0793726d665e2f` | R6-CE-01~08 결함 모델 거부값 관측 계산(R6-CE-06 R2.3 함수 실호출) + R7-CE-05 NOT_REPRODUCED 대조 |
| `evidence/original-protection-audit.json` | 3,221 | `a14df17af6220617d70a65ff9c810de56576d5a69bb3cbf99963a1cd29eb7b7e` | 동결 입력 7루트(R2A/R2B/R2C/R2.1/R2.2/R2.3/R2.4) 실행 전·후 매니페스트 대조(변경 0) |
| `evidence/output-isolation-audit.json` | 10,931 | `ac9bb1acf1502238bdd1fa45a3eec96635136e9bff3047b0f9415e182c6e9089` | sys.addaudithook 쓰기 감사(허용 밖 0·출력 루트 21·격리 샌드박스 340·동결 입력 변경 0) |
| `evidence/output-isolation-reproduction-probe.json` | 4,258 | `b04b38dd713051093067fda4941fc614441b01f1e87f1c646282fb07ed6986e1` | 패키지 임시 사본+외부 출력 루트 전체 재실행(69/69 PASS·사본 변경 0·동결 입력 변경 0·출력 루트 전용) (R7-CE-02) |
| `evidence/output-root-rejection-tests.json` | 4,076 | `91654fd46041fc9af3d7ec67965f016b071975f1ac489ff0f50f3049037d73ba` | --output-root 중첩·동일·상위 지정 거부 시험(10대상 전부 exit 2·OUTPUT_ROOT_REJECTED·대상 불변) (R7-CE-06) |
| `evidence/parent-cache-contact-and-output-path.json` | 2,516 | `b7279df049d3d8db3a22ef7a675a6209027b6a2c3b6d7b0acd01d7a8653923f9` | R2.3 부모 캐시 접촉 이력(R2.3-PARENT-CACHE-CONTACT-01) + R2.4 출력 경로 결함 기록 + R2.5 격리 실행 정책(부모 쓰기 0·__pycache__ 0) |
| `evidence/post-consumption-boundary-evaluation-r2-5.json` | 11,163 | `a20083272d5b831d357a0fc5cbcd80aacc5a81dc92587f41d0128ba221e2cb7c` | 부작용 경계 진리표 8행 평가(8/8 일치·폐쇄 조건 위반 0) (R7-CE-07) |
| `evidence/preservation-905-recheck.json` | 956 | `4300bf76f4a0b108add3a2ee7362c2ad4cc2f66196bdc56a45f6096c03f43ffa` | 905 보존 기준선 재해시 + 관리 루트 39개 추가 경로 실측(added=0·MEASURED·0/0/0) |
| `evidence/preservation-scope-synthetic-test.json` | 2,436 | `1f0661f925118f5717309632ddd7246be8ebf967f6d54944e40df3470361c210` | 합성 관리 범위 추가 경로 검출 시험(추가 1 검출·범위 밖 미계수·미정의 범위 NOT_MEASURED) (R7-CE-03) |
| `evidence/r2-1-regression-run.json` | 831 | `134890dd32283977aed8b7641d7dc6e935b19d18a378546c29af280503b8d4f1` | R2.1 검사기 임시 사본 재실행 결과 요약(48/48 PASS·음성 대조 9/9·gate PASS, R2.1 원본 무수정) |
| `evidence/r2-2-regression-run.json` | 762 | `cee2cec162c0fc60cb064628b86d1a9bb593995477f8bfe6e4652e1f8914b4d3` | R2.2 검사기 임시 사본 재실행 결과 요약(53/53 PASS·음성 대조 9/9·gate PASS, R2.2 원본 무수정) |
| `evidence/r2-3-regression-run.json` | 1,040 | `dcfaf50a61d13a1bb16940b501605ef648935b14daebe57b86429709be01e462` | R2.3 검사기 임시 사본 재실행 결과 요약(73/73 PASS·음성 대조 5/5·gate PASS, R2.3 원본 무수정) |
| `evidence/r4-ce-01-12-state-evaluation-r2-5.json` | 94,412 | `4907cdade8249760d842ffd9627ea72d67edca53e7d779c554e48dec47e86eea` | R4-CE-01~12 R2.5 재평가 결과(정상 모델 수락 12/12·결함 모델 거부 12/12·일치 12/12) |
| `evidence/r5-ce-01-10-state-evaluation-r2-5.json` | 165,828 | `6b3e3a325330d16ae62ea6c3bf04635a6bc129248b59456b7b77eccf21e804b9` | R5-CE-01~10 R2.5 재평가 결과(정상 모델 수락 10/10·결함 모델 거부 10/10·일치 10/10) |
| `evidence/r6-ce-01-08-state-evaluation.json` | 34,652 | `75f5df79b05e9148cdcba93485130fff41b0e3896352b9651ef0924f9a8d9ac2` | R6-CE-01~08 상태 계산 결과(정상 모델 수락 8/8·결함 모델 거부 8/8·일치 8/8; R6-CE-06 결함 모델 관측 계산 교체) |
| `evidence/r6-ce-run.log` | 1,718 | `6a588098d0d1099b7787c9c7f707d3d40f90b285667f81cd10dc79e79bdd9a60` | R6-CE-01~08 단독 실행 로그 (SUMMARY total=8 match=8 normal_model_accepted=8 defect_model_rejected=8 all_pass=True) |
| `evidence/r7-ce-01-07-state-evaluation.json` | 40,159 | `12650ae2425457a2fb3cbe88c1637cffea213ff8577eeef807e919910a3eb996` | R7-CE-01~07 상태 계산 결과(정상 모델 수락 7/7·결함 대조 6/7 true+R7-CE-05 대조 입력 false(NOT_REPRODUCED) 기대·match 7/7·all_pass=true) |
| `evidence/r7-ce-run.log` | 1,680 | `3eaf0b487db99d2064fd07b820ee0fa82746ab99c8d85d3629d8fae4bc61e8ae` | R7-CE-01~07 단독 실행 로그 (SUMMARY total=7 match=7 all_pass=True) |
| `evidence/sha256sums-check.txt` | 1,614 | `a359095fb69df9892611c25dddf21e0eda1bd795b4fa79ca46d32e3577f232e8` | R2.5 SHA256SUMS 검증 출력 (36/36 OK; 체크섬 대상 제외) |
| `evidence/verification-result.json` | 57,379 | `09b0d5460028313112b2c0d7f3874562bcc0962d92e385b6f32f63f7f5ceda4c` | 통합 검사기 실행 결과 — 69검사 69 PASS·양성 65·음성 대조 4/4·gate PASS·R7-CE 7/7·R6-CE 8/8·R5-CE 10/10·R4-CE 12/12·진리표 29/29 |
| `evidence/verification-run.log` | 12,808 | `01486cd36ada61c920b52e1652ef296d9a98312d1ee4bed0e55cbdf75b310ec5` | 통합 검사기 실행 로그 (69/69 PASS, gate=PASS) |
| `fixtures/fixture-r7-ce-inputs-r2-5.json` | 4,440 | `f1e231b2185afce33957c2f69d0cb4207c2c7cfbb226c06da1f3f558e3fa6c93` | R7-CE-01~07 입력·기대값 (CP-05 A1 요청 불일치·격리 재현·합성 보존 추가·3분기 동등성·대조 입력·출력 루트 거부·부작용 경계 8행) |
| `verify_r2_5_integrated.py` | 248,346 | `6d5f190bb16b565cad8f69c2095c395801a6a224129c5feb87b8cbbc6c37c4a0` | R2.5 통합 검사기 (69검사, --output-root 격리·감사 훅·동결 입력 전후 대조·접두 1회·소비 경계 도출·보존 관리 범위·재현 탐사, R7-CE 7건·R6-CE 8건·R5-CE 10건·R4-CE 12건 재평가, R2.3/R2.2/R2.1 회귀) |
| **합계 38파일** | **821,505** | — | 원본 `sha256sum -c` 36/36 OK(자기 제외) |

### 1.3 참조 커밋의 R2.4 29파일 · R2.3 30파일 · R2.2 32파일 · R2.1 31파일 · R2 원본 78파일 (이 게시물에 재게시하지 않음)

- **R2.4 유효 정정(부모 커밋 `9f3606bb15c1fc4ef406613a30861dc29eab272f`, `iaas-c1-remediation-r2-4-pilot-026/r2-4-state-binding-correction/` 29파일 / 664,141 B)** — R2.5 계약이 amend하는 R2.4 공통 전이 계약(`d61a1e5c…`)·공통 소비 상태 계약(`75ff13b7…`)·R2.4 검사기(`da109b2d…`)·R2.4 변경 정본(`7095e79e…`)이 여기에 있습니다. **R2.4 원본은 읽기 전용이며 직접 재실행하지 않았습니다.** raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/9f3606bb15c1fc4ef406613a30861dc29eab272f/iaas-c1-remediation-r2-4-pilot-026/r2-4-state-binding-correction/<경로>` (`SHA256SUMS.txt` 27/27 OK)
- **R2.3 유효 정정(부모 커밋 `71a143a0e9fd72f7d28b0a24a12a8162f258fb21`, `iaas-c1-remediation-r2-3-pilot-025/r2-3-state-evidence-correction/` 30파일 / 843,358 B)** — R2.4 패치의 베이스인 R2.3 `PATCH-R2-3-01` 누적 적용 뷰(`be89bf9e…`, 25,157 B). raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/71a143a0e9fd72f7d28b0a24a12a8162f258fb21/iaas-c1-remediation-r2-3-pilot-025/r2-3-state-evidence-correction/<경로>` (`SHA256SUMS.txt` 28/28 OK)
- **R2.2 유효 정정(커밋 `9ac5245362ec09d0fad278a6a0e15aaa0d070a77`, `iaas-c1-remediation-r2-2-pilot-024/r2-2-entry-evidence-correction/` 32파일 / 475,631 B)** — R2.2 `PATCH-R2-2-01~03` 누적 적용 뷰와 R2.2 계약 4종·검사기·R4-CE 반례. raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/9ac5245362ec09d0fad278a6a0e15aaa0d070a77/iaas-c1-remediation-r2-2-pilot-024/r2-2-entry-evidence-correction/<경로>` (`SHA256SUMS.txt` 30/30 OK)
- **R2.1 유효 정정(커밋 `dd2727a04ec8ebb019f2fa4669d8a769edbb12c8`, `iaas-c1-remediation-r2-1-pilot-023/r2-1-integrated-correction/` 31파일 / 397,297 B)** — R2.1 `PATCH-01~07` 적용 뷰와 R2.1 계약 7종·검사기·반례 15건. raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/dd2727a04ec8ebb019f2fa4669d8a769edbb12c8/iaas-c1-remediation-r2-1-pilot-023/r2-1-integrated-correction/<경로>` (`SHA256SUMS.txt` 29/29 OK)
- **R2 원본(커밋 `c90dbcafc27fb422e255cb0178a4c62b76d1ba03`, `iaas-c1-remediation-r2-pilot-022/`)** — R2-A `r2-a-sequence-ledger/` 24파일 / 887,495 B · R2-B `r2-b-auth-binding/` 22파일 / 910,981 B · R2-C `r2-c-manifest-prea/` 32파일 / 1,762,341 B = **78파일 / 3,560,817 B**, 재해시 78/78 무변경. raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/c90dbcafc27fb422e255cb0178a4c62b76d1ba03/iaas-c1-remediation-r2-pilot-022/<경로>`

### 1.4 먼저 읽을 순서 (권장)

1. `r2-5-consumption-isolation/00-R2-5-CHANGELOG.md` — R2.5 변경 정본(§1 지적 집계·N01~N05 정정 요약, §2 변경 파일, §3 검사기 실행, §4 검증 결과, §5 유지 사항·잔여 한계)
2. `r2-5-consumption-isolation/contracts/` 정본 계약 4종(SSOT) — `c1-r2-5-post-consumption-failure-contract.json`(N01) · `c1-r2-5-output-path-isolation-contract.json`(N02) · `c1-r2-5-branch-parity-and-negative-control-contract.json`(N03·N04) · `c1-r2-5-preservation-management-scope-contract.json`(N05) + `c1-r2-5-contract-index.json`
3. `r2-5-consumption-isolation/02-VALID-ARTIFACT-MAP.md` — 유효 검사기·계약·fixture·입력 대응표(sha256 핀 포함), `R2.5-MR-01~04` 대응, 재현 방법
4. `r2-5-consumption-isolation/fixtures/fixture-r7-ce-inputs-r2-5.json` — `R7-CE-01~07` 입력·기대값
5. `r2-5-consumption-isolation/03-R7-COUNTEREXAMPLES-R2-5.md` — `R7-CE-01~07` 결과 표 + 부작용 경계 진리표 + R2.4 정적 결함 서명
6. `r2-5-consumption-isolation/01-FINDINGS-CLOSURE-MATRIX.json` — `C1R24-N01~N05` 폐쇄 매트릭스(변경 파일·검사 ID·증거·유지 CLOSED)
7. `r2-5-consumption-isolation/verify_r2_5_integrated.py` · `evidence/verification-result.json` · `evidence/verification-run.log` · `evidence/r7-ce-run.log` · `evidence/r6-ce-run.log` — 통합 검사기(69검사)와 실행 결과
8. `r2-5-consumption-isolation/evidence/` — `r7-ce-01-07-state-evaluation.json` · `post-consumption-boundary-evaluation-r2-5.json` · `failure-branch-evaluation-r2-5.json` · `branch-parity-evaluation-r2-5.json` · `connected-path-transition-log-r2-5.json` · `negative-control-evaluation-r2-5.json` · `output-isolation-audit.json` · `original-protection-audit.json` · `output-root-rejection-tests.json` · `output-isolation-reproduction-probe.json` · `preservation-905-recheck.json` · `preservation-scope-synthetic-test.json` · `parent-cache-contact-and-output-path.json` · `r6-ce-01-08-state-evaluation.json` · `r4-ce-01-12-state-evaluation-r2-5.json` · `r5-ce-01-10-state-evaluation-r2-5.json` · `entry-state-truth-table-r2-5.json` · `applied-views-r2-5.json` · `r2-3-regression-run.json` · `r2-2-regression-run.json` · `r2-1-regression-run.json` · `sha256sums-check.txt`

## 2. R2.5 보완 요약 — `C1R24-N01~N05` (5/5) 1:1 매핑

### 2.1 `C1R24-N01~N05` 1:1 요약 (상세는 `00-R2-5-CHANGELOG.md`·정본 계약)

| ID | 최종 심각도 | 결함(원문 요약) | R2.5 정정 | 정본 계약·반례 | 검사 |
|---|---|---|---|---|---|
| `C1R24-N01` | **High** | CP-04에서 소비 확정 뒤 CP-05 A1 결합 실패 시 실패 결과가 소비 이전 상태(`NOT_APPLICABLE_BEFORE_CONSUMPTION`, `consumption_preserved=false`)를 반환 | 접두 실패 결과를 실제 합성 전이 카운터 + 공통 소비 상태 결정표(`derive_consumption_state_r2_4`)에서 도출(`derive_prefix_consumption_outcome`). CP-05 실패 → `CONSUMED_CONFIRMED_ANCHOR_NOT_FIXED`·`CONSUMED_CONFIRMED`·`consumption_preserved=true`·qualifier `ANCHOR_NOT_FIXED_AFTER_CONSUMPTION`·`BLOCKED_CONSUMPTION_PRESERVED`·`APPROVAL_REUSE_FORBIDDEN`·`blocked=true`·`auto_reconsume=0`·`auto_resume=0`. CP-04 실패 → `CRR_CREATED_CONSUMPTION_NOT_CONFIRMED`(공통 결정표 `UNKNOWN`/`PARTIAL_CONSUMPTION_EVIDENCE`). CP-01~03 → `BEFORE_CONSUMPTION`. R2.4 `request_identity_mismatch` 단일 행을 CP-04·CP-05 두 행으로 분리 | `contracts/c1-r2-5-post-consumption-failure-contract.json` · `R7-CE-01·07` | `C-01`,`C-03`,`C-04`,`K-01`,`K-07`,`K-08`,`L-04` |
| `C1R24-N02` | **High** | `--out`으로 최종 결과만 분리하고 보조 증거 다수를 `HERE/evidence`에 직접 덮어씀 | 모든 생성 파일을 `--output-root` 아래에만 기록(`out_path()` 단일 헬퍼). 동결 입력과 같거나 내부·상위·패키지 비-증거 경로이면 **실행 전 exit 2(`OUTPUT_ROOT_REJECTED`)**. `sys.addaudithook` 쓰기 감사로 허용 밖 쓰기 0 실측, 실행 전·후 동결 입력 7루트 매니페스트 대조, 패키지 임시 사본 + 외부 출력 루트 전체 재실행(재현 역할)으로 격리 검증 | `contracts/c1-r2-5-output-path-isolation-contract.json` · `R7-CE-02·06` | `L-01`,`L-02`,`L-03`,`L-04`,`K-02`,`K-06`,`K-08`,`A-11`,`H-06` |
| `C1R24-N03` | **Medium** | `s08_normal` 분기가 공통 CP-01~05를 두 번 실행하고 첫 결과를 대체, `blocked=false` 고정 | `run_connected_failure_branch`가 접두를 분기당 정확히 1회 실행(`PREFIX_CALL_COUNTER` 실측)하고 `state_after_cp05`를 정상 후속에 직접 인계(정상 후속 접두 호출 0, `HANDED_OFF_FROM_BRANCH_PREFIX`). `cp05_output_state_pin == cp06_input_state_pin` 확인. `blocked`는 `COMPUTED_NORMAL_PATH`/`COMPUTED_DISPATCH_ELIGIBILITY`/`COMPUTED_S08_ENTRY_STATE`에서 파생 | `contracts/c1-r2-5-branch-parity-and-negative-control-contract.json` · `R7-CE-04` | `C-03`,`C-04`,`C-07`,`K-04`,`K-08`,`L-04` |
| `C1R24-N04` | **Medium** | R6-CE-06 `defect_model_rejected=True` 상수 | `judge_defect_model_rejection(observation, expected_defect)`가 실제 R2.3 `consume_to_s07` 호출 관측(step id·CP-02 부재·전이 1/1/1/0/0)과 신규 공통 경로의 동일 입력 차단(CP-02·전이 0)을 기대 결함 서명과 대조해 계산. 미재현 시 `NOT_REPRODUCED`·`defect_model_rejected=false`. R7-CE-05 대조 입력에서 `NOT_REPRODUCED` 반환 확인 | `contracts/c1-r2-5-branch-parity-and-negative-control-contract.json` · `R7-CE-05` | `J-01`,`J-02`,`K-05`,`K-08`,`F-01`,`L-04` |
| `C1R24-N05` | **Medium** | A-03이 추가 경로를 열거하지 않고 `changed_missing_added = bad/miss/0` | `measure_preservation_scope()`가 기준선 905 엔트리의 상위 2경로 요소로 도출한 관리 루트 39개 아래 현재 파일 전부를 `os.walk`로 열거해 차집합을 `added`/`added_paths`로 기록(`added_status=MEASURED`). 관리 엔트리 905·고유 경로·중복 수 각각 계산. 측정 범위 미정의는 `added=null`·`NOT_MEASURED`(0 하드코딩 금지) | `contracts/c1-r2-5-preservation-management-scope-contract.json` · `R7-CE-03` | `A-03`,`K-03`,`K-08`,`H-06` |

- `R7-CE-01~07` 요약(상세 `03-R7-COUNTEREXAMPLES-R2-5.md`): R7-CE-01 HSA-P1 `CRQ-001`·CP-04 소비 결합 `CRQ-001` 정상·CP-05 A1 결합 요청만 `CRQ-002` → CP-05 종료, 전이 1/1/0/0/0, `CONSUMED_CONFIRMED_ANCHOR_NOT_FIXED`·`CONSUMED_CONFIRMED`·`consumption_preserved=true`·`REUSE_FORBIDDEN`·blocked·미소비 반환 금지 · R7-CE-02 별도 최종 출력 경로 + 격리 사본에서 `--output-root <외부 임시 루트>` 전체 재실행 → 재현 역할 69/69 gate PASS, 사본 패키지 신규/변경/누락 0·사본에 `evidence/` 미생성, 동결 입력 7루트 다이제스트 동일, 자식 쓰기 감사 허용 밖 0, 출력 루트에 기대 증거 전건 존재 · R7-CE-03 합성 관리 범위(루트 2·파일 3)에 관리 범위 내 신규 파일 1개 추가 → `added=1`·`added_paths=["scopeA/sub/added-extra.json"]`, 범위 밖 파일 추가에도 `added=1`(경계 밖 미계수), 측정 범위 `None` → `added=null`·`added_status=NOT_MEASURED`·`0/0/NOT_MEASURED` · R7-CE-04 정상·실행 신원 불일치·환경 재검증 실패 3분기 → 분기별 접두 호출 1/1/1, 정상 후속 접두 호출 0(`HANDED_OFF_FROM_BRANCH_PREFIX`), `cp06_input_state_pin == cp05_output_state_pin` 및 3분기 `cp05_output_state_pin` 동일, `blocked_derived_from` 계산 파생 · R7-CE-05 대조 입력(R2.3 fixture의 `state_s04_entry_initial.effects.crr_present=true`, 최초 진입 실패) 실제 `consume_to_s07` 호출 → CP-01 종료(전이 0/0/0/0/0), 같은 판정 함수가 `NOT_REPRODUCED`·`defect_model_rejected=false` 반환(R6-CE-06 실제 결함 1/1/1/0/0·CP-02 부재에는 `DEFECT_REPRODUCED`·true) · R7-CE-06 `--output-root`를 동결 R2.4/R2.4 evidence/R2.3/R2.2/R2.1/R2A/R2B/R2C/downloads(상위)/패키지 디렉터리로 지정 → 10개 대상 전부 exit 2·`OUTPUT_ROOT_REJECTED`·대상 전후 스냅샷 동일(쓰기 0) · R7-CE-07 CP-01/02/03 이전 실패·CP-04 결합 실패·CP-05 A1 실패·CP-06 신원 불일치·CP-07 재검증 실패·정상 dispatch 8행 → 8/8행 일치, CP-04 `1/0/0`·`UNKNOWN`, CP-05 `1/1/0`·`CONSUMED_CONFIRMED`·보존 true·blocked, CP-06/07 `1/1/1/0/0`·보존 true·blocked, 정상 `1/1/1/1/1`·blocked false, 폐쇄 조건(`approval_consumed=1`인데 미소비 의미 상태를 반환하는 경로 없음) 위반 0. 평가 유형: `R7-CE` 정상 모델 수락 7/7, 결함 모델 대조 6건 `true` + R7-CE-05 대조 입력은 기대대로 `false`(`NOT_REPRODUCED`), `all_pass=true`.
- 재사용·자동 재개 금지 유지: 소비 보존 상태에서 `reuse_state=REUSE_FORBIDDEN`, `auto_resume_state=DISABLED`, `auto_reconsume=0`, `auto_resume=0`.

### 2.2 추가 자료 요청 `R2.5-MR-01~04` 대응 (Astra Round 7 §19)

| 요청 ID | 요청 자료 (Round 7 §19) | R2.5 산출물 | 상태 |
|---|---|---|---|
| R2.5-MR-01 | 소비 확정 이후 실패 상태 — CP-04/CP-05 실패 계약 분리, 각 실패 지점의 합성 전이 카운터, CP-04 성공·CP-05 실패 시 소비 상태, 미소비·소비 미확정·소비 확정·A1 미완료 구분, `R7-CE-01,07` 결과 | `contracts/c1-r2-5-post-consumption-failure-contract.json` · `fixtures/fixture-r7-ce-inputs-r2-5.json` · `evidence/post-consumption-boundary-evaluation-r2-5.json` · `evidence/failure-branch-evaluation-r2-5.json` · `evidence/connected-path-transition-log-r2-5.json` · `evidence/r7-ce-01-07-state-evaluation.json#R7-CE-01,07` | 포함 |
| R2.5-MR-02 | 독립 재현 출력 격리 — 입력 전용 루트와 출력 전용 루트, 실제 생성 대상 전체 목록, 원본과 출력 경로 중첩 방지, 별도 임시 사본에서의 검사 실행 증거, 실행 전후 동결 원본 목록·크기·핀 비교, `R7-CE-02,06` | `verify_r2_5_integrated.py` · `contracts/c1-r2-5-output-path-isolation-contract.json` · `evidence/output-isolation-audit.json` · `evidence/original-protection-audit.json` · `evidence/output-root-rejection-tests.json` · `evidence/output-isolation-reproduction-probe.json` · `evidence/parent-cache-contact-and-output-path.json` · `evidence/r7-ce-01-07-state-evaluation.json#R7-CE-02,06` | 포함 |
| R2.5-MR-03 | 정상·실패 분기 동등성 및 결함 모델 판정 — CP-01~05 공통 실행 호출 횟수, CP-05 출력 상태와 각 CP-06 입력의 직접 연결, 정상 분기 `blocked` 계산 근거, R6-CE-06 과거 결함 모델 실제 비교 조건, 결함 미재현 시 음성 대조 실패 여부, `R7-CE-04,05` | `verify_r2_5_integrated.py` · `contracts/c1-r2-5-branch-parity-and-negative-control-contract.json` · `evidence/branch-parity-evaluation-r2-5.json` · `evidence/negative-control-evaluation-r2-5.json` · `evidence/r6-ce-01-08-state-evaluation.json` · `evidence/r7-ce-01-07-state-evaluation.json#R7-CE-04,05` | 포함 |
| R2.5-MR-04 | 보존 범위 및 최종 회귀 — 905개 관리 엔트리 추가 경로 검출 가능 범위, 관리 엔트리와 고유 경로 구분, 실제 추가 검출 또는 `NOT_MEASURED`, `R7-CE-03`, 기존 회귀 검사, 변경 파일별 정정 전후 요약, 제출 체크섬 및 부모 무접촉 이력 | `contracts/c1-r2-5-preservation-management-scope-contract.json` · `evidence/preservation-905-recheck.json` · `evidence/preservation-scope-synthetic-test.json` · `evidence/r2-3-regression-run.json` · `evidence/r2-2-regression-run.json` · `evidence/r2-1-regression-run.json` · `evidence/verification-result.json` · `00-R2-5-CHANGELOG.md` · `SHA256SUMS.txt` | 포함 |

### 2.3 누적 적용 순서와 적용 뷰 해시

| 단계 | 패키지 | 적용 뷰/패치 | 비고 |
|---|---|---|---|
| ① | `PILOT-022` R2 원본 (78파일, 커밋 `c90dbcaf…`) | 기준 원본, `PATCH-01~07`의 대상 | 무변경 참조 |
| ② | `PILOT-023` R2.1 (31파일, 커밋 `dd2727a0…`) | `PATCH-01~07` 적용 뷰 7종 | 무변경 베이스(`A-07`) |
| ③ | `PILOT-024` R2.2 (32파일, 커밋 `9ac52453…`) | `PATCH-R2-2-01~03` 누적 적용 뷰 3종 | 무변경 베이스(`A-09`) |
| ④ | `PILOT-025` R2.3 (30파일, 커밋 `71a143a0…`) | `PATCH-R2-3-01` 누적 적용 뷰 `be89bf9e…` 25,157 B | 무변경 베이스(`A-10`) |
| ⑤ | `PILOT-026` R2.4 (29파일, 커밋 `9f3606bb…`) | `PATCH-R2-4-01` 누적 적용 뷰 `b67084d0…` 26,595 B | 무변경 베이스(재계산 일치) |
| ⑥ | `PILOT-027` R2.5 (38파일) | **적용 뷰 패치 없음** — `r2_5_changes_applied_view=false`, R2.4 적용 뷰·이전 적용 뷰 전건 재계산 대조만 | 계약 amend 4종(동결 원문 무수정) |

- R2.1 적용 뷰 7종(`PATCH-01~07`)·R2.2 누적 적용 뷰 3종(`PATCH-R2-2-01~03`)·R2.3 누적 적용 뷰(`PATCH-R2-3-01`, `be89bf9e…` 25,157 B)·R2.4 누적 적용 뷰(`PATCH-R2-4-01`, `b67084d0…` 26,595 B)는 매 실행 재계산 대조 결과 전건 일치합니다(`evidence/applied-views-r2-5.json`, `A-07`·`A-09`·`A-10`). R2.5는 적용 뷰를 변경하지 않습니다.
- R2.5 계약 4종의 `amends.*.sha256`은 실제 R2.4 동결 파일 해시와 일치합니다(`H-04`, `originals_modified=false`). R2.5 `post-consumption-failure-contract`가 R2.4 공통 전이 계약의 `request_identity_mismatch` 행을 CP-04·CP-05 두 행으로 분리 대체하며, R2.4 공통 소비 상태 결정표 7행은 유지한 채 적용 범위를 접두 실패 결과까지 확장합니다.
- R2.5 원본 38파일은 ① `PILOT-022` R2 원본(78파일, 3,560,817 B) ② `PILOT-023` R2.1 산출물(31파일, 397,297 B) ③ `PILOT-024` R2.2 산출물(32파일, 475,631 B) ④ `PILOT-025` R2.3 산출물(30파일, 843,358 B) ⑤ `PILOT-026` R2.4 산출물(29파일, 664,141 B) 중 어느 것도 변경하지 않았습니다 — 각각 재해시·핀 일치(`A-01`, `A-07`, `A-09`, `A-10`, `A-11`). R2.4 원본은 직접 재실행하지 않았습니다.

### 2.4 R2.4에서 유지되는 것 (변경 0 — Round 7 §18.2)

- GO 3판정 분리(`CANDIDATE_PRESTART_ALLOWED`·`GO_RELEASE_ALLOWED`·`GO_RECORD_ACCEPTED`)와 `GO_INVARIANTS_VERIFIED` 사후 조건화 (`H-03`)
- 후보 1 dispatch 단일화(S09 단일 지점·S10 후보 1 Running부터·재평가 금지) (`H-03`)
- 자격 범위 그룹 4종·HK Reader 2저장소 읽기 구조, S08 시점 통일, `#27`(`NOT_RUN` 유지) (`H-03`, `H-06`)
- `C1R23-N01`·`C1R23-N03`·`C1R23-N04` CLOSED 유지(Round 7), `C1R23-N02` PARTIAL 유지(공통 전이·요청 신원·CP-02 추적·접두 1회·차단 파생 보강으로 직접 연결 부분 해소), `C1R22-N01`·`C1R22-N03`·`C1R22-N04`·`C1R22-N05` CLOSED 유지, `C1R21-N02`·`C1R21-N03` CLOSED 유지, `C1R2-N02`·`N04`·`N06` CLOSED 유지, R2.1 계약 7종 핀 유지(`H-05`)
- N04 의도된 의미 변경 유지: `R4-CE-06` 소비 상태는 `NOT_CONSUMED → UNKNOWN(PRIOR_ATTEMPT_EVIDENCE_CONFLICT)`이고 `R4-CE-07`은 `CONSUMED_CONFIRMED_BY_ANCHOR` 유지(`G-06`); 사전 소비 주입 단위시험은 `PRECONSUMED_FIXTURE_UNIT_TEST`로 표기하며 연결 경로 증거로 계상하지 않음(`F-04`)
- ES04 선행 검증·승인 재사용 금지·자동 재개 금지·합성 상태 전이 외 실제 외부 부작용 0 유지(`C-01`, `C-05`, `C-06`, `E-01~E-05`)

## 3. R2.5 검증 결과 요약 (작성자 로컬 읽기 전용, 외부 변경 0회)

- **원본 체크섬**: `r2-5-consumption-isolation/` **38파일 / 821,505 B** 전부 원본 바이트와 동일. 원본 `SHA256SUMS.txt` 자기 제외 **36/36 OK**(제외 규칙: 전체 38파일 − `SHA256SUMS.txt` − 검증 후 생성되는 `evidence/sha256sums-check.txt` = 36); 상위 `SHA256SUMS.txt` **40항목**(제어 2 + 원본 38) 자기 제외, `sha256sum -c` **40/40 OK**.
- **통합 검사기 `verify_r2_5_integrated.py`**(248,346 B, sha256 `6d5f190bb16b565cad8f69c2095c395801a6a224129c5feb87b8cbbc6c37c4a0`): **총 69검사 — 69 PASS / 0 FAIL, 양성 65 · 음성 대조 4/4 검출, gate = PASS**(`evidence/verification-result.json`, 로그 `evidence/verification-run.log`). 그룹별: `A_INPUT_INTEGRITY` 11(R2 원본 78파일 재해시 무변경·R2.1 31파일 핀 일치·R2.2 32파일 무변경·R2.3 30파일 무변경·R2.4 29파일 무변경·적용 뷰 재계산·보존 905 관리 범위 실측 `0/0/0`·경계 플래그·민감정보 `PASS_0_HITS`·색인 핀·부모 보호) · `B_N01_STRICT_ATOM` 5 · `C_N02_COMMON_TRANSITION` 8 · `D_N03_REQUEST_BINDING_CP02_TRACE` 5 · `E_N04_CONSUMPTION_STATE_COMMON_V1` 5 · `F_R6_CE_TABLE` 4 · `G_R4_R5_RECHECK` 6 · `H_REGRESSION` 6 · `I_MATRIX_DOC` 3 · `J_NEGATIVE_CONTROL` 4(음성 대조) · `K_R7_CE_TABLE` 8 · `L_OUTPUT_ISOLATION` 4.
- **도달 가능성(정의)**: `NORMAL_PATH_REACHABLE` = 공통 CP-01~05(접두 1회) + CP-06~10 **10단계 완주 ∧ CP-02 입력·판정·출력 핀 완전 ∧ 요청 신원 사슬 일치**이며 개별 최초성 결과의 논리곱이 아니다. `STATIC_STRUCTURE_CHECKS=PASS` · `NORMAL_PATH_REACHABLE=true` · `R6_CE_ALL_PASS=true` · `R5_CE_ALL_PASS=true` · `R4_CE_ALL_PASS=true` · `R7_CE_ALL_PASS=true` · `POST_CONSUMPTION_BOUNDARY_ALL_MATCH=true` · `POST_CONSUMPTION_CLOSURE_CONDITION_SATISFIED=true` → gate PASS. 합성 상태 전이 `{crr_created:1, approval_consumed:1, a1_fixed:1, eol_created:1, candidate1_dispatched:1}`, 실제 외부 부작용(CRR·소비·EOL·제품 dispatch·자동 재소비·자동 재개) 전건 0. 요청 신원 사슬 `HSA_P1_PRE_ASSIGNED = S05_CRR = S06_CRO_CONSUMPTION = S07_A1 = S08_REVALIDATION_TARGET = CRQ-001`, `cp02_evidence_complete=true`, 정상 경로 접두 호출 1회, `cp05_output_state_pin == cp06_input_state_pin`.
- **`R7-CE-01~07` 결과**: 정상 모델 수락 **7/7**, 결함 모델 대조 6건 `true` + 대조 입력 R7-CE-05는 기대대로 `false`(`NOT_REPRODUCED`), 일치 **7/7**, `all_pass=true` (`evidence/r7-ce-01-07-state-evaluation.json`, `evidence/r7-ce-run.log`, `03-R7-COUNTEREXAMPLES-R2-5.md`). 부작용 경계 진리표 8행 8/8 일치·폐쇄 조건 위반 0(`evidence/post-consumption-boundary-evaluation-r2-5.json`).
- **`R6-CE-01~08` 결과**: 정상 모델 수락 **8/8**, 결함 모델 거부 **8/8**, 일치 **8/8** (`evidence/r6-ce-01-08-state-evaluation.json`; R6-CE-06 결함 모델 계산 교체). **`R5-CE-01~10` R2.5 재평가**: 일치 **10/10**, 정상 수락 10/10, 결함 모델 거부 10/10(`evidence/r5-ce-01-10-state-evaluation-r2-5.json`). **`R4-CE-01~12` R2.5 재평가**: 일치 **12/12**, 정상 수락 12/12, 결함 모델 거부 12/12(`evidence/r4-ce-01-12-state-evaluation-r2-5.json`).
- **상태 진실표**: S04 14행 + S08 15행 = **29행, 29/29 일치**(`evidence/entry-state-truth-table-r2-5.json`).
- **R2.3 회귀**: R2.3 산출물 임시 사본에서 `verify_r2_3_integrated.py` 재실행 → **73/73 PASS, 음성 대조 5/5, gate PASS**(`evidence/r2-3-regression-run.json`). **R2.2 회귀**: 임시 사본 재실행 → **53/53 PASS, 음성 대조 9/9, gate PASS**(`evidence/r2-2-regression-run.json`). **R2.1 회귀**: 임시 사본 재실행 → **48/48 PASS, 음성 대조 9/9, gate PASS**(`evidence/r2-1-regression-run.json`).
- **출력 격리·원본 보호**: `--output-root`는 패키지 `evidence/`로 지정해 생성했고(분류 `R2_5_PACKAGE_EVIDENCE_DIR`), `sys.addaudithook` 쓰기 감사에서 허용 밖 쓰기 **0**(출력 루트 21 · 격리 임시 샌드박스 340, 고유 쓰기 경로 449). 실행 전·후 동결 입력 7루트(R2A/R2B/R2C/R2.1/R2.2/R2.3/R2.4) 매니페스트 다이제스트 동일·변경 0·`__pycache__` 0(`evidence/output-isolation-audit.json`, `evidence/original-protection-audit.json`). `--output-root` 중첩 거부 시험 10대상 전부 실행 전 exit 2(`OUTPUT_ROOT_REJECTED`)·대상 전후 불변(`evidence/output-root-rejection-tests.json`). 패키지 임시 사본 + 외부 임시 출력 루트 전체 재현(재현 역할) 69/69 gate PASS·사본 패키지 신규/변경/누락 0·사본에 `evidence/` 미생성·동결 원본 불변(`evidence/output-isolation-reproduction-probe.json`).
- **보존 905 기준선**: **905엔트리 / 44,750,230 B · changed 0 · missing 0 · added 0 = `0/0/0`**, 관리 루트 **39개** 실측 열거(905파일), `added_status=MEASURED`(`evidence/preservation-905-recheck.json`); 합성 관리 범위 시험에서 신규 파일 1개 추가 시 `added=1` 검출·범위 밖 파일 미계수·미정의 범위 `NOT_MEASURED` 확인(`evidence/preservation-scope-synthetic-test.json`).
- **부모 캐시 접촉 0**: 과거 `R2.3-PARENT-CACHE-CONTACT-01` 이력은 운영 이력으로만 보존하고, R2.4 출력 경로 결함(`C1R24-N02`) 기록 후 R2.5는 R2.4 폴더에서 재실행하지 않았으며, 과거 검사기(R2.3/R2.2/R2.1)는 `tempfile` 임시 사본으로만 import·실행(`sys.dont_write_bytecode=True`·`PYTHONDONTWRITEBYTECODE=1`)했습니다. 부모 경로 쓰기 0, 부모 `__pycache__` 생성 0, 실행 후 부모 파일 수 R2 78 · R2.1 31 · R2.2 32 · R2.3 30 · R2.4 29, `pycache_dirs=[]`(`evidence/parent-cache-contact-and-output-path.json`).
- **재현 방법**: `python3 verify_r2_5_integrated.py --output-root <동결 입력과 겹치지 않는 별도 출력 루트>`. `--output-root`가 동결 입력과 같거나 내부·상위이면 실행 전 exit 2로 거부합니다. 기본 출력은 동결 입력이 아닌 시스템 임시 격리 루트입니다. **동결 R2.4 폴더나 R2.5 원본 폴더에서 직접 재실행하지 말고, 먼저 패키지 임시 사본과 별도 출력 루트를 구성해 주세요.**
- **민감정보 스캔(작성자 로컬)**: `PASS_0_HITS`; 게시 전 스테이징 사전 스캔도 `PASS_0_HITS`(41파일 / 994,702 B).
- **상태 유지**: `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=false`, `PRE_A=NOT_RUN`, `PRE_A_SATISFIED=0`, `HK_D7=NOT_ISSUED`, `EXECUTION=BLOCKED`, 실제 663건 `NOT_RUN`, `actual_billing_microusd=null`, `additional_charge_ceiling_microusd=0`, `C1=PARTIAL`, `C1_CURRENT_STATE=UNCONFIRMED`.
- **미확인·잔여 위험**: ① R2.5는 **설계·계약·합성 상태 전이·정적 검사기** 수준만 다룹니다 — 구현 0, 외부 접속 0, 자격 발급 0, 조직·저장소 변경 0, PRE-A 실측 0, 제품 663건 0. ② 연결 경로·요청 신원 사슬(`CRQ-001` 등)·CP-02 핀·소비 상태 입력은 합성 스키마·합성 식별자이며 실제 원장·환경 레코드와의 매핑은 DG-4 구현 단계 과제입니다. ③ 결함 모델 판정 중 R6-CE-06은 실제 R2.3 함수 호출 관측으로, R7-CE-01~04·06·07의 결함 서명은 R2.4 동결 검사기 원문의 정적 서명으로 계산합니다(실제 R2.4 실행은 금지). ④ 관리 루트 밖(다운로드의 신규 버전 폴더·임시 출력 등)은 관리 경계 밖이므로 추가로 세지 않습니다. ⑤ 조직 전체 동시 침해, 실제 공통 저장소·레지스트리 판독 구현체의 스키마 강제, VM-2 환경 재검증·RV-30 실제 관측은 미수행입니다. ⑥ 첫 재dispatch 보수적 차단 정책·`/workspace/c1/`·`ownership_epoch` 초기 1·후보 잔여 360초는 DG-1 HK 결정 사안 유지, `execution_plan_sha256=null/NOT_COMPUTED` 유지. ⑦ **폐쇄 주장은 설계·계약·상태 계산 수준이며 Astra Round 8 독립 검토 전 최종 확정이 아닙니다**.

## 4. 이 게시물의 경계·투명 고지

- **게시**: HK 승인 **#181634**(2027-01-01 00:44:09 KST 카드 답변 ① "R2.5 단일 통합 정정 바로 착수 (5건 + R7-CE-01~07, 완료 시 Pilot-027 자동 게시)")에 따라 `rhk103/DART-`(감사자료 전용 비공개 저장소)에 새 폴더 `iaas-c1-remediation-r2-5-pilot-027/`만 추가하는 **단일 비강제 fast-forward 커밋**. 부모 커밋(git parent) = `9f3606bb15c1fc4ef406613a30861dc29eab272f`(`IAAS Pilot-026` 게시 커밋, 무변경), `parent_iaas_commit` = `9f3606bb…`(`Pilot-026`), `grandparent_reference_commit` = `71a143a0e9fd72f7d28b0a24a12a8162f258fb21`(`Pilot-025`), R2 원본 참조 = `c90dbcafc27fb422e255cb0178a4c62b76d1ba03`(`Pilot-022`). 기존 폴더 수정·삭제 0, 강제 푸시 0, `D-03` 미혼합, `rhk103/dart` 무접촉.
- **구성**: 제어 3파일(`00-CASE-MANIFEST.json`, `01-REVIEW-REQUEST.md`, `SHA256SUMS.txt`) + 원본 38파일(`r2-5-consumption-isolation/`) = **41파일 / 994,702 B**. 아카이브(zip 등) 없음.
- **R2 원본 78파일 · R2.1 산출물 31파일 · R2.2 산출물 32파일 · R2.3 산출물 30파일 · R2.4 산출물 29파일 미재게시**: `r2_78_files_republished: false`, `r2_1_31_files_republished: false`, `r2_2_32_files_republished: false`, `r2_3_30_files_republished: false`, `r2_4_29_files_republished: false`. R2 원본 78파일(3,560,817 B)은 커밋 `c90dbcaf…`의 `iaas-c1-remediation-r2-pilot-022/`를, R2.1 산출물 31파일(397,297 B)은 커밋 `dd2727a0…`의 `iaas-c1-remediation-r2-1-pilot-023/`을, R2.2 산출물 32파일(475,631 B)은 커밋 `9ac52453…`의 `iaas-c1-remediation-r2-2-pilot-024/`를, R2.3 산출물 30파일(843,358 B)은 부모 커밋 `71a143a0…`의 `iaas-c1-remediation-r2-3-pilot-025/`를, R2.4 산출물 29파일(664,141 B)은 부모 커밋 `9f3606bb…`의 `iaas-c1-remediation-r2-4-pilot-026/`을 그대로 참조합니다. 동결 원본은 어떤 파일도 수정·재실행하지 않았습니다(재해시·핀 일치).

**투명 고지 (HK 결정·제안값·변경점 — 검토 시 판단 근거로 봐 주세요)**

1. **DG-1 대기**: Round 7 판정에서도 DG-1(설계 확정)은 `CONDITIONAL`입니다. HSA 확장 필드(`bound_run_identity`·`start_authorization_seq`·`prestart_common_repo_ref_snapshot`)의 HK dispatch 수동 동작 포함 채택, 첫 재dispatch 보수적 차단 정책, `S04-G1`·#27 해석 분리, 방안 A, `/workspace/c1/` 제어 루트, ALL_445, 읽기·쓰기 자격 분리, 신규 저장소 2개는 모두 **HK 결정 대상**입니다. R2.5는 이들을 채택·승인으로 선언하지 않으며, 정정본 제출 후 **결정 대기** 상태입니다.
2. **제안값 `/workspace/c1/`**: 신규 C1 코드 루트 **`/workspace/c1/`**은 **미승인 제안값**입니다(HK-D2 경로 레이아웃 승인 대상). `ownership_epoch` 초기 1, 후보 잔여 창 360초도 제안값 그대로입니다.
3. **`execution_plan_sha256 = null` / `EXECUTION_PLAN_SHA256_STATUS=NOT_COMPUTED`**: `execution_plan_id`·`execution_id`는 HK-D7 발급 시 HK가 부여하므로 R2.5에서도 임의 값·digest를 만들지 않았습니다. `candidate_roster_sha256`도 독립 재산출하지 않았습니다.
4. **HSA 기록의 HK 부담**: 소비 시도 1회당 HSA-P1 1건(확장 필드 포함), Phase-2 시작 승인 1건(HSA-P2), 앵커 1건당 RSC 스냅샷 — 모두 HK 기존 수동 commit 흐름에 붙습니다.
5. **검증 성격**: R2.5는 설계·계약·합성 상태 전이·정적 검사기 수준만 다룹니다. 구현 0, 외부 접속 0, 자격 발급 0, 조직·저장소 변경 0, PRE-A 실측 0, 제품 663건 0. 실제 GitHub raw 원문 재접속이나 외부 대조는 하지 않았고 로컬 R2·R2.1·R2.2·R2.3·R2.4 원본 폴더(읽기 전용)를 기준으로 했습니다.
6. **원본 고유 인용 유지(투명 고지)**: 동결 원본 `r2-5-consumption-isolation/`의 내부 `case_id`는 작성 당시의 부모 IAAS 케이스(`IAAS-C1-REMEDIATION-DESIGN-PILOT-026`)를 가리키고 `source_round`는 이 정정이 응답하는 직전 회차(Round 7)를 가리킵니다. 동결 원본은 바이트 그대로 유지했습니다. 이 게시물의 `case_id`는 `IAAS-C1-REMEDIATION-DESIGN-PILOT-027`(round 8), 부모 IAAS 케이스는 `Pilot-026`입니다.
7. **부모 캐시 접촉 이력과 무접촉 재발 방지**: 과거 R2.3 제작 당시 R2.2 폴더에 생겼다가 제거된 `__pycache__` 이력(`R2.3-PARENT-CACHE-CONTACT-01`)을 소급 승인 없이 운영 이력으로만 보존합니다. Astra Round 7가 지적한 R2.4의 출력 경로 결함(`C1R24-N02`) 때문에 **R2.4 원본 폴더에서는 직접 재실행하지 않았고**, R2.5 검사기는 과거 검사기(R2.3/R2.2/R2.1)와 부모 산출물을 `tempfile` 임시 사본으로만 import·실행하며 `sys.dont_write_bytecode=True`·`PYTHONDONTWRITEBYTECODE=1`을 적용합니다. 실행 중 부모 경로 쓰기 0·부모 `__pycache__` 생성 0을 확인했고(`evidence/parent-cache-contact-and-output-path.json`), 부모 파일 수 R2 78·R2.1 31·R2.2 32·R2.3 30·R2.4 29가 그대로입니다. 독립 재현은 `python3 verify_r2_5_integrated.py --output-root <별도 출력 루트>`로만 하고, 동결 입력과 같거나 내부·상위 경로는 실행 전에 거부됩니다. 동결 R2.5 원본 폴더에서 직접 재실행하면 원본 `evidence/`와 `SHA256SUMS.txt` 핀이 바뀌므로 패키지 임시 사본에서 실행해 주세요.
8. **체크섬 제외 규칙**: R2.5 원본 `SHA256SUMS.txt`는 전체 38파일 − `SHA256SUMS.txt` − `evidence/sha256sums-check.txt` = **36항목**(자기 제외, 비순환, 36/36 OK). 상위 `SHA256SUMS.txt`는 **40항목** = 제어 2파일 + 원본 38파일이며 자기 자신을 제외합니다.
9. **원본 경로 문자열**: 원본 문서 안의 샌드박스 경로 문자열(`/workspace/...`)과 `iaas-interop/inbox/...` 인용 경로는 기존 Pilot-001~026과 동일하게 원본 그대로 게시·고지합니다. 개인정보·시크릿·VM IP·전화·이메일은 0건(`PASS_0_HITS`)입니다.
10. **의도된 의미 변경·유지 고지**: N04 정정으로 `R4-CE-06` 소비 상태는 `NOT_CONSUMED`에서 `UNKNOWN(PRIOR_ATTEMPT_EVIDENCE_CONFLICT)`로 변경됐고 `R4-CE-07`은 `CONSUMED_CONFIRMED_BY_ANCHOR`를 유지합니다(`G-06`). 사전 소비 상태를 직접 주입하는 단위시험은 `PRECONSUMED_FIXTURE_UNIT_TEST`로 표기하며 연결 경로 증거로 계상하지 않습니다(`F-04`). R2.5는 적용 뷰 패치가 없고, R2.4 계약의 `request_identity_mismatch` 단일 행만 CP-04·CP-05 두 행으로 분리 대체합니다.
11. **오딧 훅·합성 경계 고지**: `sys.addaudithook` 쓰기 감사는 이번 실행 프로세스 및 재현 역할 자식 프로세스에서 관측된 쓰기 이벤트를 기록한 것이며, 격리 임시 샌드박스 쓰기는 허용 목록으로 분류했습니다(허용 밖 0). 모든 상태 전이는 합성이며 실제 외부 부작용은 전건 0입니다.
12. **공개 저장소**: 인터넷 누구나 볼 수 있고 Git 이력은 영구 보존됩니다. **최종 승인권자**: HK 단독. 이 패키지는 승인 기록·환경 지정서·실행 권한이 아니며 어떤 권한도 부여하지 않습니다(`approval_issued=false`).

## 회신 형식 (요청) — 맨 마지막 요약 JSON 블록

**상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `round: 8`, `approval_issued: false`)를 붙여 달라.**

구체적으로:

1. **본문 = 상세 기술 검토 보고서**: 회신 첫머리부터 사람이 읽는 상세 보고서를 작성해 주세요. ① 전체 판정과 근거, ② `C1R24-N01~C1R24-N05` 5건별 R2.5 보완 검토 결과와 근거(문서·행·수치·해시 핀), ③ `R2.5-MR-01~R2.5-MR-04` 각 자료의 확인 결과, ④ `R7-CE-01~07` 결과와 `R6-CE-01~08`·`R4-CE-01~12`·`R5-CE-01~10` R2.5 재평가·음성 대조 검토, ⑤ `DG-1~DG-6` 결정 게이트 R2.5 재검토(특히 DG-1 대기·제안값·`execution_plan_sha256=null`), ⑥ 누적 적용 순서(PILOT-022 → PILOT-023 → PILOT-024 → PILOT-025 → PILOT-026 → PILOT-027)·적용 뷰 정합성과 R2.3/R2.2/R2.1 회귀, 출력 격리·원본 보호·재현 경계, 신규 결함·잔여 위험·경계 표기 검토, ⑦ 권고 조치(`recommended_disposition`)를 **생략·요약 없이 전부** 적어 주세요.
2. **맨 마지막 = 기계 검증용 요약 JSON 블록 하나**: 상세 보고서 본문이 끝난 뒤, 문서의 **맨 마지막**에 ```` ```json ... ``` ```` 코드 블록 **하나**를 두고 그 안에 아래 형식의 JSON 객체 **하나**를 넣어 주세요.

요약 JSON 필수 필드(`IAAS-ASTRA-REPLY-V1`):

- `transport_version`: `"IAAS-ASTRA-REPLY-V1"`
- `case_id`: `"IAAS-C1-REMEDIATION-DESIGN-PILOT-027"`
- `in_reply_to`: `"IAAS-C1-REMEDIATION-DESIGN-01"` (동일 스레드 원 작업 단위)
- `reply_to_message_id`: `"MSG-08fd9b4fde9149844dc6b40b5786b3de"` (`00-CASE-MANIFEST.json`의 `message_id` 값)
- `round`: `8`
- `auditor`: `"ASTRA"`
- `manifest_sha256`: `00-CASE-MANIFEST.json` **파일 바이트 그대로**의 SHA-256 (64자리 소문자 hex)
- `verdict`: `"PASS"`(R2.5가 요구를 충족하고 중대한 결함 없음) / `"CONDITIONAL"`(조건·수정 권고 있음) / `"FAIL"`(중대 결함·구조 오류로 추가 수정 필요) / `"BLOCK"`(파일을 읽지 못함)
- `rationale`: 전체 판정 이유 1문장 이상
- `finding_disposition_review`: 객체 하나에 `C1R24-N01`~`C1R24-N05` **5개 키**. 각 값: `{"disposition": "CLOSED|PARTIAL|OPEN|NOT_VERIFIED", "summary": "판정 요약", "evidence_ref": "확인한 파일·행·수치"}`
- `r2_5_mr_review`: 객체 하나에 `R2.5-MR-01`~`R2.5-MR-04` **4개 키**. 각 값: `{"disposition": "ACCEPTED|PARTIAL|MISSING", "summary": "...", "evidence_ref": "..."}`
- `decision_gate_review`: 객체 하나에 `DG-1`~`DG-6` **6개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}`
- `focus_reviews`: 객체 하나에 아래 **12개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}` — 키: `c1r24_n01_post_consumption_failure_state_review`, `c1r24_n02_output_path_isolation_and_original_protection_review`, `c1r24_n03_branch_parity_single_prefix_review`, `c1r24_n04_defect_model_rejection_observed_evaluation_review`, `c1r24_n05_preservation_management_scope_review`, `r7_ce_01_07_state_evaluation_and_negative_control_review`, `r6_ce_01_08_and_r4_r5_recheck_review`, `cumulative_application_order_and_applied_views_review`, `r2_3_r2_2_r2_1_regression_and_closed_preservation_review`, `r2_originals_r2_1_r2_2_r2_3_r2_4_non_republished_reference_review`, `preservation_905_scope_boundary_and_parent_cache_zero_touch_review`, `internal_consistency_and_hash_pin_review`
- `artifacts_verified`: 읽고 확인한 파일의 `{"artifact_id", "sha256"}` 목록 — 값은 `00-CASE-MANIFEST.json`의 `files[]` 사용(예: `REQUEST` = 이 문서, `r2-5-consumption-isolation/00-R2-5-CHANGELOG.md`, `r2-5-consumption-isolation/contracts/c1-r2-5-post-consumption-failure-contract.json` 등). 최소한 `REQUEST`와 R2.5 변경 정본을 포함해 주세요.
- `findings`: 신규로 발견한 사항 배열(없으면 `[]`). 각 원소: `{"id", "severity": "Critical|High|Medium|Low|Info", "summary", "evidence_ref"(선택), "status": "OPEN|CLOSED|PARTIAL|NOT_VERIFIED"}`
- `additional_material_requests`: 추가 자료 요청 배열(없으면 `[]`). 각 원소: `{"request_id", "paths", "reason"}`
- `approval_issued`: **항상 `false`** — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `issued_at_utc`: 회신 시각 UTC (예: `2027-01-01T02:30:00Z`)
- (권장, 선택) `recommended_disposition`, `verification_scope`, `handover`

요약 JSON 골격(값은 직접 확인해서 채웁니다):

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-C1-REMEDIATION-DESIGN-PILOT-027",
  "in_reply_to": "IAAS-C1-REMEDIATION-DESIGN-01",
  "reply_to_message_id": "MSG-08fd9b4fde9149844dc6b40b5786b3de",
  "round": 8,
  "auditor": "ASTRA",
  "manifest_sha256": "<00-CASE-MANIFEST.json 바이트의 SHA-256>",
  "verdict": "CONDITIONAL",
  "rationale": "...",
  "finding_disposition_review": {
    "C1R24-N01": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R24-N02": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R24-N03": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R24-N04": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R24-N05": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."}
  },
  "r2_5_mr_review": {
    "R2.5-MR-01": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "R2.5-MR-02": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "R2.5-MR-03": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "R2.5-MR-04": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."}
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
    "c1r24_n01_post_consumption_failure_state_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "c1r24_n02_output_path_isolation_and_original_protection_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "c1r24_n03_branch_parity_single_prefix_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "c1r24_n04_defect_model_rejection_observed_evaluation_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "c1r24_n05_preservation_management_scope_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "r7_ce_01_07_state_evaluation_and_negative_control_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "r6_ce_01_08_and_r4_r5_recheck_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "cumulative_application_order_and_applied_views_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "r2_3_r2_2_r2_1_regression_and_closed_preservation_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "r2_originals_r2_1_r2_2_r2_3_r2_4_non_republished_reference_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "preservation_905_scope_boundary_and_parent_cache_zero_touch_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "internal_consistency_and_hash_pin_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  },
  "artifacts_verified": [
    {"artifact_id": "REQUEST", "sha256": "<01-REVIEW-REQUEST.md의 sha256>"},
    {"artifact_id": "r2-5-consumption-isolation/00-R2-5-CHANGELOG.md", "sha256": "<해당 파일 sha256>"},
    {"artifact_id": "r2-5-consumption-isolation/contracts/c1-r2-5-post-consumption-failure-contract.json", "sha256": "<해당 파일 sha256>"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2027-01-01T02:30:00Z"
}
```
