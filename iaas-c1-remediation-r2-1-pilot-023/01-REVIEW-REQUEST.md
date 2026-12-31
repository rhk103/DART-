# 01 — IAAS C1 설계 보완 R2.1 (`IAAS-C1-REMEDIATION-DESIGN-01-R2.1`) 독립 기술 검토 요청서 (`IAAS-C1-REMEDIATION-DESIGN-PILOT-023`)

- 케이스 ID: `IAAS-C1-REMEDIATION-DESIGN-PILOT-023` · 파일럿 ID: `IAAS-C1-REMEDIATION-DESIGN-PILOT-023` · 작업 단위: `IAAS-C1-REMEDIATION-DESIGN-01-R2.1` — **C1 설계 보완 R2.1 단일 통합 정정본(31파일, 397,297 B)** 독립 재검토 의견 요청
- 검토 단계: **C1 보완형 설계 스레드(`c1-remediation-design-01`) round 4** — Round 3(`IAAS-C1-REMEDIATION-DESIGN-R2-PILOT-022-R3`, `FAIL · RETURN_FOR_NARROW_INTEGRATION_CORRECTION_R2_1`)에 대한 **R2.1 단일 통합 정정 응답**입니다. `IAAS-BRIDGE-01`(Round 10 `PASS`), `READINESS-01`(종결), `EL-R1`(종결), `D-03`과 별개입니다.
- 선행 제출: `IAAS-C1-REMEDIATION-DESIGN-PILOT-022` — 게시 커밋 **`c90dbcafc27fb422e255cb0178a4c62b76d1ba03`** (`iaas-c1-remediation-r2-pilot-022/`, 81파일 = R2 원본 78파일 3,560,817 B + 제어 3파일) · `message_id` `MSG-b0e52805c5ecf4fc43979baa99c4f32f` — **원본 무변경**.
- **전체 R2 원본 78파일은 이번 게시물에 재게시하지 않습니다(`r2_78_files_republished: false`).** R2 원본은 부모 커밋 `c90dbcafc27fb422e255cb0178a4c62b76d1ba03`의 `iaas-c1-remediation-r2-pilot-022/`(R2-A `r2-a-sequence-ledger/` 24 · R2-B `r2-b-auth-binding/` 22 · R2-C `r2-c-manifest-prea/` 32)을 그대로 참조합니다. R2.1 패치의 대상 원본 경로·`target_original.sha256`은 모두 그 부모 커밋의 R2 원본 파일을 가리킵니다.
- 회신 대상: Astra Round 3 독립 검토 보고서(`IAAS-C1-REMEDIATION-DESIGN-R2-PILOT-022-R3`, `reply-raw.txt` 3,294줄, 138,301 B, sha256 `108137ce90c954636d6433ea671031df1aa8087951ae01515f0c0e1743bd7072`, Handover v14.13) — 판정 `FAIL`, **기존 `C1R1-N01~N09` CLOSED 6 / PARTIAL 3 / OPEN 0**, **신규 6건 `C1R2-N01~N06` — 최종 유효 집계 `Critical 1 / High 4 / Medium 1`**(`count_erratum`: 본문 초기 `1/3/2` 표기는 오기이며 §18.1·§24·§26 최종 JSON의 `1/4/1`이 최종 유효), 추가 자료 요청 `R2.1-MR-01~04`, 권고 처분 `RETURN_FOR_NARROW_INTEGRATION_CORRECTION_R2_1` · 권고 다음 작업 단위 `IAAS-C1-REMEDIATION-DESIGN-01-R2.1`
- 기준선: `IAAS-BRIDGE-01-R8.1-PILOT-019` Round 10 `PASS`(합성·정적, 커밋 `5773d6b64f75a1cf2f495031ee9e2eba99127dab`) · `C1 = PARTIAL` · `C1_CURRENT_STATE = UNCONFIRMED` · `C2`(자택 PC/WSL) 제외(2026-12-29 HK 결정) · `C3` 미검토 · `D-03` 완전 분리
- 최종 승인자: `HK`(단독) · **`approval_issued: false`** · **`REAL_EXECUTION_LAYER_READY=false`** · **`PRE_A=NOT_RUN`** · **`HK_D7=NOT_ISSUED`** · **`EXECUTION=BLOCKED`** · **실제 제품 663건 `NOT_RUN`** · **`d03_isolated: true`** · **`d03_mixed: false`** · **`iaas_only: true`** · **`execution_count: 0`** · **`real_regression_663_executed: 0`** · `additional_charge_ceiling_microusd: 0` · `actual_billing_microusd: null`
- 생성: 2026-12-31T09:34:51Z · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 중계: `HK`
- `message_id`: `MSG-6864f72d85b56426d934a9a4056040e8` (`00-CASE-MANIFEST.json`의 `message_id`와 동일)
- 이 폴더의 `r2-1-integrated-correction/` **31파일**은 `/workspace/downloads/iaas-c1-r2-1-integrated-correction-20261231/` 원본 **바이트 그대로**입니다(원본 `SHA256SUMS.txt` 자기 제외 **29/29 OK** — R2-B 체크섬 제외 규칙과 동일하게 `SHA256SUMS.txt`와 검증 후 생성된 `evidence/sha256sums-check.txt`를 제외한 29항목). 상위 `SHA256SUMS.txt`는 33항목 = 제어 2파일 + 원본 31파일, 자기 제외·비순환입니다. 승인 발급은 하지 않으며, **검토 의견만** 회신해 주세요.
- 이 게시물은 **IAAS 전용**입니다(`D-03` 감사 폴더·산출물과 무관·미혼합, `d03_isolated: true`, `d03_mixed: false`).
- 이 폴더를 추가하는 커밋의 부모(git parent)는 **`c90dbcafc27fb422e255cb0178a4c62b76d1ba03`**(현재 `main` HEAD = 직전 IAAS 게시 `Pilot-022`, `parent_iaas_commit`)입니다. 이번 커밋은 새 폴더 `iaas-c1-remediation-r2-1-pilot-023/`만 추가하고 기존 `iaas-*`·`d03-*` 폴더들은 수정·삭제하지 않습니다.
- **링크는 커밋 고정 `raw` URL만 사용합니다**(일반 `github.com` 폴더 화면(`tree`) 링크는 쓰지 않습니다).

## 0. 목적과 회신 요청 (요약)

1. Astra Round 3가 지적한 **신규 6건 `C1R2-N01~N06` (최종 유효 집계 Critical 1 · High 4 · Medium 1)** 전건을 **단일 통합 책임 아래 하나의 R2.1 통합 정정본**으로 정리했습니다. Round 3가 명시적으로 요청한 대로 **전체 78개 R2 원본을 반복 제출하지 않고**, 신규 6건과 직접 관련된 계약(`contracts/`)·패치(`patches/`)·반례·차이표·통합 검사기만 제출합니다. 변경점과 직접 관련된 반례만 독립 재검토해 주세요.
2. **기존 종결 항목은 재개하지 않습니다**: Round 2·3에서 이미 `CLOSED`로 판정된 `C1R1-N02`, `C1R1-N04`, `C1R1-N05`, `C1R1-N06`, `C1R1-N08`, `C1R1-N09`, 기존 `C1D-N01·N04·N09·N12·N14·N15·N16·N17·N18`, 그리고 `BRIDGE-01 R8.1`, `READINESS-01`, `EL-R1`은 재개가 필요 없습니다. Round 3에서 `PARTIAL`로 남은 `C1R1-N01`, `C1R1-N03`, `C1R1-N07`은 이번 신규 6건(`C1R2-N01`, `C1R2-N02`, `C1R2-N06`)과 직접 연결된 부분만 다루었습니다.
3. R2.1의 핵심 정정을 중점 확인해 주세요:
   - **`C1R2-N02` (Critical) — 사전 시작 자격·GO 전달 자격·사후 영속 검증의 3분리와 S09/S10 dispatch 유일성**: `PRODUCT_START_ALLOWED`는 **사전 시작 자격 `CANDIDATE_PRESTART_ALLOWED`의 별칭**(child fork 이전 판정 하나)으로 고정하고 `GO_INVARIANTS_VERIFIED`를 사전 논리곱에서 **제거**(`forbidden_atoms`). S10 child 준비·RUNNING 영속 후 GO 신호 직전에 **`GO_RELEASE_ALLOWED`** 평가, `GO_SENT` 영속 후 R8.1 GO 8불변조건은 **`GO_RECORD_ACCEPTED`(사후)**로 평가 시점만 이동(삭제·약화 없음; 실패 시 소비 보존·재사용 금지·자동 재시도 0·`product_started=UNKNOWN`·`EXECUTION_UNCERTAIN`). **S09에서 후보 1 Eligibility·Dispatch까지 1회만 완료**(`dispatch/<execution_id>/1-<candidate_id>.json` create-only CAS, S09는 `PRODUCT_START_ALLOWED` 평가·child fork·GO 신호 없음), **S10은 후보 1 Running부터**(재평가·재영속 금지, 두 번째 시도는 `DISPATCH_ALREADY_PERSISTED`). 후보 2~4는 S10에서 Eligibility→Dispatch→Running→Completion, `PRIOR_CANDIDATES_TERMINAL_SUCCESS`·`CG-11 COMMON_REPO_INDEPENDENT_FRESHNESS_CONFIRMED`·`CG-12 CANDIDATE_CREDENTIAL_ISOLATION_RECHECK` 추가. 단일 상태표·정상 경로 52단계·12 gate 평가·원소 생산 ordinal < 평가 ordinal(위반 0).
   - **`C1R2-N01` (High) — 공통 저장소 전체 회귀 신뢰 경계(L-A1/L-A2)와 독립 기록**: `iaas-evidence` 3브랜치 전체 회귀를 탐지하기 위해 **HK 통제 저장소에만 두는 독립 기록 3종** — `HK_RSC`(모든 앵커 payload의 `evidence_repo_ref_snapshot`: `ledger/v1`·`consumption-requests/v1`·`execution-ownership/v1` head OID 스냅샷, `iaas-anchors`, `RSC-V1` 조상·동일 판정 실패 시 `COMMON_REPO_REGRESSION_DETECTED`), `HSA-P1`(HK Phase-1 Start Authorization, `iaas-approvals`, HK가 Phase-1 consume workflow dispatch 시 커밋, VM-1 `CRR.request_id`와 일치 강제), `HSA-P2`(HK Phase-2 Start Authorization, `iaas-approvals`, 같은 execution_id 다른 run이면 `SECOND_PHASE2_START_AUTHORIZATION_CONFLICT`). 파생 상태 DER-01/03 → `CONSUMPTION_ATTEMPT_AUTHORIZED_BUT_EVIDENCE_ABSENT` / `PHASE2_START_AUTHORIZED_BUT_OWNERSHIP_ABSENT` → `COMMON_REPO_LOSS_OR_RESTORE_SUSPECTED` → BLOCKED(자동 재소비·재개 0), 읽기 실패·형식 오류 → `INDEPENDENT_EVIDENCE_UNAVAILABLE` fail-closed. 미확인 재개 금지 NR-01~05, `CONSUMPTION_ELIGIBLE`에 `HK_PHASE1_START_AUTHORIZATION_MATCHES`·`COMMON_REPO_INDEPENDENT_FRESHNESS_CONFIRMED`, `DISPATCH_ELIGIBLE`에 `HK_PHASE2_START_AUTHORIZATION_MATCHES`·`COMMON_REPO_INDEPENDENT_FRESHNESS_CONFIRMED`, 매 후보 GO에 CG-11 편입.
   - **`C1R2-N03` (High) — `anchor_kind`와 전역 단조 고유 `anchor_seq` 분리**: `anchor_kind ∈ {A0_GENESIS, A1_CONSUMPTION_OWNERSHIP, A2_EXECUTION_PROGRESS, A3_FINAL}`에 종류별 고정 순번 없음. `anchor_seq`는 `ledger_instance_id`별 **전역 유일·단조(0부터 간격 없이 1씩)** 발행 순서 부여, `previous_checkpoint_ref`·`previous_receipt_sha256` + 기존 앵커 필수 10필드 + `evidence_repo_ref_snapshot`. `AC-02_R2_1`·`AC-03_R2_1`(같은 seq·다른 payload 또는 다른 kind → `ANCHOR_CONFLICT`, 같은 seq·같은 payload는 재열람)·`AC-08`(A0 1·seq 0, A1 1, A2 ≥1 `PRE_FINAL_ACCEPTANCE` 필수, A3 1·마지막)·`AC-09`(A1은 `RECOVERY_RESOLUTION`이 아닌 A2보다 먼저)·`AC-10`. 선택적 고정점 4종(`FIRST_DISPATCH_FIXED` — S09 dispatch 기록만 요구, 후보 영수증 미요구 / `CANDIDATE_PROGRESS` 후보별 최대 1회 / `PRE_FINAL_ACCEPTANCE` S12 필수 / `RECOVERY_RESOLUTION`). 정상 추가 A2는 수락, 실제 충돌 A2만 거부.
   - **`C1R2-N04` (Medium) — 자격 1개 = 명시적 저장소 범위 그룹 1개 + 균일 권한 집합 1개**: 정본 문구를 "하나의 기계 자격 = 하나의 명시적 저장소 범위 그룹(집합) + 그 집합 전체에 균일하게 적용되는 하나의 권한 집합"으로 고정. 범위 그룹 4종(`WF_REPO_READ_GROUP`{iaas-sim: contents read, actions read} · `EVIDENCE_RW_GROUP`{iaas-evidence: contents read+write} · `HK_APPROVAL_ANCHOR_READ_GROUP`{iaas-approvals, iaas-anchors: contents read} · `NONE` 후보 자격 0). HK Reader 2저장소 읽기 구조(Phase-1·Phase-2 검증 스텝별로 approvals·anchors를 균일 읽기, 후보 접근 0·쓰기 0) 명시, 금지 표현 활성 0건, R2-B 설계 L125 문구 정정 명세(`PATCH-08`).
   - **`C1R2-N05` (High) — 자격 발급 전후 검증 경계 4단계(L1~L4)와 PRE-A #27 정확한 증거 정의**: **L1(`PRE-A-27`, HK-D7 이전, `requires_actual_issued_credential=false`)** — 조직·저장소 권한 인벤토리(E27-01)·workflow permissions 선언 대조(E27-02)·발급 통제·발급 주체 분리(E27-03)·자격별 허용 범위 정책 대조(E27-04)·후보 자격 격리 구조(E27-05), 비밀값·토큰·세션·OIDC JWT 제외. **L2(`S04-G1` 신규, HK-D7·실제 발급 이후·S04 이전, `requires_actual_issued_credential=true`)** — 실제 선택 저장소 범위·부여 권한 집합·수명주기·대상별 읽기 접근 결과·발급 주체/실행 주체 분리·후보 분리(ES04-01~05). **L3(S08 RV-19·RV-20 + 매 후보 GO CG-12)** 후보 컨텍스트 자격 0. **L4(DG-6 CLOSURE EVIDENCE)** 종료 후 회수·만료·잔존 확인(누락 시 `FINAL_ACCEPTANCE_UNCONFIRMED`). 발급 전 게이트에 실발급 자격을 요구하는 모델은 순서 모순으로 거부. `CONSUMPTION_ELIGIBLE`에 `POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED` 추가. #27 현재 상태 `NOT_RUN` 유지.
   - **`C1R2-N06` (High) — R2-C 활성 계약의 S08 시점 전수 통일**: R2-C `01-PRE-A-28-CHECKLIST-R2.json`의 `c1_execution_environment_revalidation` 객체 교체(`PATCH-01`: `position` "S06 승인 소비 → S07 HK A1 → S08 VM-2 실제 환경 재검증(RV-30) → DISPATCH_ELIGIBLE → S09/S10", `revalidation_stage=S08`, `pre_consumption_revalidation_required=false`, `vm1_product_input_access_required=false`, S08 불일치 시 소비 보존·재사용 금지·자동 재시도 0·`product_started=false`·`execution=BLOCKED`, `semantic_invariants` 6종 추가, 기존 N09 4종 유지). `execution-input-manifest.json` 445건 `measurement_phase` 전수 교체(`PATCH-02`: `PRE-A + EXECUTION_PRE_CONSUME + POST` → **`PRE-A + S08_EXECUTION_VM_REVALIDATION + POST`**, 다른 필드 변경 0, 최상위 `measurement_phase_contract_r2_1` 추가, 구형 값 거부). PRE-A MD 부록(`PATCH-09`). 활성 계약·패치 적용 뷰에서 구형 소비 전 지시 0건, R2 원본에서 구형 검출(음성 대조) 확인.
4. R2.1이 각 신규 결함의 종결 조건을 실제로 충족하는지, 트랙 간(R2-A↔R2-B↔R2-C) 및 R2 부모 커밋 원본과의 정합성, 설계에 숨은 전제·신규 결함·회귀 위험이 없는지 **원문 문서·수치·해시 핀 기준으로** 독립 검토해 주세요. 각 결함 `C1R2-N01~C1R2-N06`은 `CLOSED`/`PARTIAL`/`OPEN`/`NOT_VERIFIED` 중 하나로, 추가 자료 요청 `R2.1-MR-01~R2.1-MR-04` 각각은 `ACCEPTED`/`PARTIAL`/`MISSING` 중 하나로 판정해 주세요.
5. **회신 형식**: 기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `round: 4`, `approval_issued: false`)를 붙여 달라. 요약 JSON 블록에는 `finding_disposition_review`(`C1R2-N01~N06` 6키), `r2_1_mr_review`(`R2.1-MR-01~04` 4키), `decision_gate_review`(DG-1~DG-6), `focus_reviews`(10개 핵심 검토 항목)를 포함해 주세요. 전체 형식은 이 문서 맨 끝 **「회신 형식 (요청)」** 절에 있습니다.
6. **GitHub 본문 접근 차단 시**: 이 문서나 하위 폴더 문서를 GitHub raw URL로 읽지 못하는 상황이면(`BLOCK`), HK가 게시본 34파일 전체(원본 31파일 + 제어 3파일)를 별도 원문 묶음으로 전달할 수 있습니다. GitHub 접근이 가능하면 이 문서의 커밋 고정 raw URL을 기준으로 검토해 주세요. R2 원본 78파일은 부모 커밋 `c90dbcafc27fb422e255cb0178a4c62b76d1ba03`의 `iaas-c1-remediation-r2-pilot-022/`에서 같은 방식으로 읽을 수 있습니다.

이 요청은 **독립 기술 검토 의견 수집**용입니다. 승인 발급, 실제 제품 663건 실행, 운영 권한 확대, 게이트 상태 승격, 조직·저장소 설정 변경, 신규 자격 발급은 요청 범위가 아닙니다. 이 설계 패키지는 **승인 기록·환경 지정서·실행 권한이 아니며**, 실제 제품 `663건`은 `NOT_RUN`(실행 0회), `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=false`, `PRE_A=NOT_RUN`, `HK_D7=NOT_ISSUED`, `EXECUTION=BLOCKED` 상태를 유지합니다.

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 HK가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다. `00-CASE-MANIFEST.json`의 `files[]`에도 파일별 `raw_url`과 `sha256`이 들어 있습니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-CASE-MANIFEST.json` (매니페스트) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-1-pilot-023/00-CASE-MANIFEST.json` |
| `01-REVIEW-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-1-pilot-023/01-REVIEW-REQUEST.md` |
| `SHA256SUMS.txt` (상위 체크섬, 33항목 = 제어 2 + 원본 31, 자기 제외·비순환) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-1-pilot-023/SHA256SUMS.txt` |

### 1.2 `r2-1-integrated-correction/` — R2.1 통합 정정 원본 31파일 (397,297 B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-1-pilot-023/r2-1-integrated-correction/<경로>`

| 파일 (`r2-1-integrated-correction/<경로>`) | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `00-R2-1-INTEGRATED-CORRECTION.md` | 31,284 | `5726df9f626a9a4a270cf97966751218753e92a602b877dc2c40807c7c7f82fb` | R2.1 통합 정정 정본 (C1R2-N01~N06 1:1 매핑·Round 3 심각도 정정 1/4/1·DG-1~DG-6 현황·투명 고지·다음 단계) |
| `01-COUNTEREXAMPLES-R2-1.md` | 13,153 | `3892f983c4400bae9c0e092d5bbb59e0a56a9fe71690aea6bb7368f734932c16` | R2.1 직접 관련 반례 15건 (Astra §14.1 요구 11건 전부 + 추가 CE-01c/01d/02c + 보강 CE-15d) — 입력→기대→R2 오출력→검사 ID |
| `02-INDEPENDENT-STATIC-REVIEW.md` | 13,820 | `0edbbd7bc34a0666eab74072b79aff2bc9acde5de105976086fe6c9c8af5055e` | 독립 정적 검토 기록 — 생산 로직과 분리된 제2의 읽기(파일·줄·입력→오출력·잔여 위험) |
| `03-DIFF-SUMMARY-C1R2-N01-N06.md` | 8,064 | `8da61a99e8215a9bcac125192bf8c8cc63196bca571e632025f287b0e7486a94` | R2 원본 대비 변경 차이표 (JSON 패치 7 적용 뷰 해시·MD 패치 3·R2.1 신규 계약·지적별 변경 요약) |
| `SHA256SUMS.txt` | 2,981 | `21b9e211de427b6e865750cb05e8f2a1662fc8f0c5381e9231e4b3e7f82b8fef` | R2.1 원본 체크섬 목록 (자기 제외 29항목, 29/29 OK; evidence/sha256sums-check.txt 제외; 원본 그대로) |
| `contracts/c1-r2-1-anchor-seq-and-checkpoint-contract.json` | 11,279 | `c41bb3f8c225d7eb377885baae8a3e8f402dd24db59982756be0000082e76b2d` | R2.1 정본 계약 N03 — anchor_kind 4종·ledger_instance_id별 전역 유일·단조 anchor_seq, AC-02_R2_1/AC-03_R2_1/AC-08~10, 선택적 고정점 4종(FIRST_DISPATCH_FIXED·CANDIDATE_PROGRESS·PRE_FINAL_ACCEPTANCE·RECOVERY_RESOLUTION), 정상/복구 예시 |
| `contracts/c1-r2-1-contract-index.json` | 9,010 | `38595e8e353ef3365cae46baa36eaefa2b8ce0fd953c033ee4ad0b9e482cc21c` | R2.1 계약·패치·보고 색인 (sha256/bytes, 지적 매핑, R2.1-MR-01~04 대응) |
| `contracts/c1-r2-1-credential-lifecycle-and-pre-a-27-contract.json` | 13,324 | `5fb87ac3919757bc7db0f4157fb1a0c0f6040bbb4ceafb632a16e82f64aa2c9d` | R2.1 정본 계약 N05 — 자격 수명주기 L1(PRE-A-27 발급 전 정책 검증)·L2(S04-G1 발급 후 실효 권한)·L3(S08/GO)·L4(종료 후 회수), #27 증거 정의 E27-01~05·S04-G1 ES04-01~05·순서 모순 차단 |
| `contracts/c1-r2-1-credential-scope-group-contract.json` | 6,786 | `9c9fab4e62c0a8657740cab80ea5a7cbfe62c73f61d54b891bd7d1411fa5b11c` | R2.1 정본 계약 N04 — 자격 1개=명시적 저장소 범위 그룹 1개+균일 권한 집합 1개, 범위 그룹 4종, HK Reader 2저장소 읽기 구조, 금지 문구·문구 정정 |
| `contracts/c1-r2-1-go-release-and-dispatch-contract.json` | 25,702 | `d6254e58a59f76375fb7a4c9d23135cecceed24eec35e232886323c0240502d0` | R2.1 정본 계약 N02 — 사전 시작 자격 CANDIDATE_PRESTART_ALLOWED(=PRODUCT_START_ALLOWED)·GO_RELEASE_ALLOWED·GO_RECORD_ACCEPTED(사후), 원소 생산 시점·정상 경로 52단계·12 gate 평가·단일 상태표·S09/S10 dispatch 유일성·후보 2~4 조건 |
| `contracts/c1-r2-1-ledger-common-rollback-boundary-contract.json` | 18,696 | `7d8a4bdc4aafe67496da17a9a80be23630fbefb6ad698cf1a657a983f279c427` | R2.1 정본 계약 N01 — L-A1/L-A2 신뢰 경계, 독립 기록 3종 HK_RSC·HSA-P1·HSA-P2(HK 통제 저장소·기계 쓰기 불가), DER 파생 규칙·미확인 재개 금지 NR-01~05·잔여 한계 |
| `contracts/c1-r2-1-measurement-phase-mapping-contract.json` | 1,850 | `b2cb6448fd2725e2a24f4dc243a37be70b724964d0bef3180ee4e7827c5437b8` | R2.1 정본 계약 N06 — 445건 measurement_phase 구형→신형(PRE-A + S08_EXECUTION_VM_REVALIDATION + POST) 매핑·선행 규칙·거부 값 |
| `contracts/c1-r2-1-s08-timing-unification-contract.json` | 7,482 | `5fb74e2a826169c0aa5c2fcc1d762c9f61b885a72a2bd381aaab6737e018c9ac` | R2.1 정본 계약 N06 — 활성 시점 S08 통일·PRE-A JSON 교체 객체·measurement_phase 교체·S08 실패 보존 필드·의미상 회귀 불변조건·구형 검출 기준선 |
| `evidence/preservation-905-recheck.json` | 278 | `a8ea315f0ba40f560d311c60a65e61dae1424c73a4073dab04ba8b641006fecd` | 905 보존 기준선 독립 재해시 결과 (905엔트리/44,750,230 B, changed 0·missing 0·added 0 = 0/0/0) |
| `evidence/r2-original-go-cycle-model.json` | 3,301 | `010876f486d7298f59ff19bef9489d3151ff38c55a4ef6152d106277cc74a9f1` | N02 음성 대조 모델 — R2 원본 GO 순환(인용 5건) 사건 의존 그래프 |
| `evidence/r2-originals-baseline.json` | 16,607 | `0c1fe429c8a6bc66abced2b7fd0c059f3f5edd39b1f1346098b1cb4a353ab8f8` | R2 원본 3폴더 78파일/3,560,817 B 읽기 전용 기준선 (무변경 확인용) |
| `evidence/sha256sums-check.txt` | 1,183 | `e63cd529a2a02f48dc87da59c10f42e513110612e1e67e8ecedda6878c099ca3` | R2.1 SHA256SUMS 검증 출력 (29/29 OK; 체크섬 대상 제외) |
| `evidence/verification-result.json` | 35,805 | `d8c0700223050270d0cce2239ca99b246d6e075982641cae48a7b12fe1824e2c` | 통합 검사기 실행 결과 — 48검사 48 PASS·음성 대조 9/9·truth_table 12행·패치 적용 뷰 7종 |
| `evidence/verification-run.log` | 6,581 | `d1ff803eb855e469e53d586e5bc569efcdfe8802d6d8175b930bc90fbced5f92` | 통합 검사기 실행 로그 (48/48 PASS, gate=PASS) |
| `patches/PATCH-01.json` | 4,903 | `9171956a549e15ce217a85832989b0083b4fe19be924e885a9069f16ff86c415` | 패치 N06 — R2-C PRE-A JSON c1_execution_environment_revalidation 교체(L1272-1294)·semantic_invariants 6종 추가·r2_1_correction (적용 뷰 379e1bd9… 84,984 B) |
| `patches/PATCH-02.json` | 16,011 | `d2a5b3620970a1e41b9817235b2a7387748270a18b98bc8c01bdef383eeac6c9` | 패치 N06 — R2-C execution-input-manifest.json measurement_phase 445건 교체·measurement_phase_contract_r2_1 (적용 뷰 e339ebc3… 544,643 B) |
| `patches/PATCH-03.json` | 15,381 | `eab6e4fa8ab89a22062a51c5c41f96343d55080b3b56d5d69afefd22c825bbfa` | 패치 N03·N01 — R2-A anchor cadence 계약 AC-02/03 개정·AC-08~10·A2 고정 seq 제거·선택 고정점 (적용 뷰 59c05e0a… 19,293 B) |
| `patches/PATCH-04.json` | 19,313 | `368632cdee8d40a6bfd22e1133c8f202588ff6398ba6c99ceb40aa4497373efe` | 패치 N02·N01·N05 — R2-A eligibility separation 계약 PRODUCT_START_ALLOWED 정정·GO_RELEASE_ALLOWED/GO_RECORD_ACCEPTED·N01/N05 원소 편입 (적용 뷰 9ce4eb1f… 20,829 B) |
| `patches/PATCH-05.json` | 17,245 | `9e04a4e846a0e755d143b22db69ce2c83219e5e5b9bc76fa2e11c55f0ea15956` | 패치 N02 — R2-A candidate-go 계약 후보 단계 순서 분리·후보 1 S09 단일 지점·CG-11/12·INV-P11/12 (적용 뷰 194b83fb… 20,617 B) |
| `patches/PATCH-06.json` | 10,775 | `205cc7eac55e64c91d3cba1f4875c62ec9e4d7f5993ec9fa8280103b9d630cb2` | 패치 N02·N01·N05 — R2-A single-execution-sequence S09 후보 1 dispatch 단일·S10 후보 1 Running부터·S04/S05 진입 조건 (적용 뷰 ef6017b7… 30,042 B) |
| `patches/PATCH-07.json` | 10,486 | `f32092a88a37cb34e2fb63dcc5197555143906b7a9c5c1c8445e8a0c8d5b4e3f` | 패치 N04·N05 — R2-B approval-and-authority-boundary 범위 그룹·균일 권한·4단계 수명주기 연결 (적용 뷰 73a71a8b… 28,022 B) |
| `patches/PATCH-08-r2b-design-wording.md` | 2,218 | `8fd8d0616eb4758e1149160232623cc5fc770d4f16530e66a671c68369c7bbb7` | 패치 N04 — R2-B 설계 MD L125 문구 정정 명세 (저장소 범위→저장소 범위 그룹, HK Reader 2저장소 문장) |
| `patches/PATCH-09-prea-md-addendum.md` | 3,393 | `65baa22107a820552c25505a994e8b30ccaf96a3b7a992d6854ff3f3dc1c4972` | 패치 N06·N05 — R2-C PRE-A MD 끝 §5 R2.1 활성 시점 부록(JSON과 같은 현재 유효 시점·#27 증거 정의) |
| `patches/PATCH-10-r2a-design-md.md` | 6,631 | `18095f0b2d1f680acbfc1ecaec23b331cfe2b36f651f36343ee2b7d5cd3382d8` | 패치 N02·N03·N01 — R2-A 설계 MD L104·L133-141·L147·L266-270·A2 행·최신성 절 교체 명세 |
| `patches/PATCH-INDEX.md` | 3,395 | `2da4fefb6078d645153b233c48804e6436eedb35e5479c912c53b30c19214fff` | 패치 10종 색인 (대상·지적·핵심 delta·적용 뷰 앞 16자·op 형식) |
| `verify_r2_1_integrated.py` | 60,360 | `6a5216514cbe59cbeb029f5fa31d2ebc6c93df6c2a5b8efc2638e28680130318` | 3트랙 통합 교차 정합성 검사기 (48검사, 양성 39·음성 대조 9, 하드코딩 true 금지; --out으로 봉인 결과 덮어쓰기 방지) |
| **합계 31파일** | **397,297** | — | 원본 `sha256sum -c` 29/29 OK(자기 제외) |

### 1.3 부모 커밋의 R2 원본 78파일 (이 게시물에 재게시하지 않음 — 참조용)

R2.1 패치의 대상 원본과 변경 전 상태는 부모 커밋 `c90dbcafc27fb422e255cb0178a4c62b76d1ba03`의 `iaas-c1-remediation-r2-pilot-022/`에서 읽습니다(커밋 고정 raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/c90dbcafc27fb422e255cb0178a4c62b76d1ba03/iaas-c1-remediation-r2-pilot-022/<경로>`).

| R2 폴더 | 파일 | 바이트 | 이 게시물에서의 참조 |
|---|---:|---:|---|
| `r2-a-sequence-ledger/` | 24 | 887,495 | `PATCH-03`~`06`·`PATCH-10` 대상 (`c1-r2a-anchor-cadence-contract.json`, `c1-r2a-eligibility-separation-contract.json`, `c1-r2a-candidate-go-and-parent-invariants-contract.json`, `c1-r2a-single-execution-sequence.json`, `00-C1-R2-A-SEQUENCE-AND-LEDGER-CLOSURE.md` 등) |
| `r2-b-auth-binding/` | 22 | 910,981 | `PATCH-07`·`PATCH-08` 대상 (`c1-approval-and-authority-boundary.json`, `00-R2-B-AUTH-BINDING-DESIGN.md` L125) |
| `r2-c-manifest-prea/` | 32 | 1,762,341 | `PATCH-01`·`PATCH-02`·`PATCH-09` 대상 (`01-PRE-A-28-CHECKLIST-R2.json` L1272-1294, `execution-input-manifest.json` 445건, `01-PRE-A-28-CHECKLIST-R2.md` 끝) |
| **합계** | **78** | **3,560,817** | **재게시 0파일 · 무변경**(`PATCH-*`의 `target_original.sha256`·적용 뷰로만 관리) |

### 1.4 먼저 읽을 순서 (권장)

1. `r2-1-integrated-correction/00-R2-1-INTEGRATED-CORRECTION.md` — R2.1 통합 정정 정본(§1 정정 집계·§2 C1R2-N02·§3 N01·§4 N03·§5 N04·§6 N05·§7 N06·§8 패치·계약 목록·§9 통합 검사·§10 DG-1~DG-6·§11 투명 고지·§12 다음 단계)
2. `r2-1-integrated-correction/contracts/` 정본 계약 7종(SSOT) — `c1-r2-1-go-release-and-dispatch-contract.json`(N02)·`c1-r2-1-ledger-common-rollback-boundary-contract.json`(N01)·`c1-r2-1-anchor-seq-and-checkpoint-contract.json`(N03)·`c1-r2-1-credential-scope-group-contract.json`(N04)·`c1-r2-1-credential-lifecycle-and-pre-a-27-contract.json`(N05)·`c1-r2-1-s08-timing-unification-contract.json`·`c1-r2-1-measurement-phase-mapping-contract.json`(N06) + `c1-r2-1-contract-index.json`
3. `r2-1-integrated-correction/patches/` — `PATCH-01~07`(JSON, `expected_old_canonical_sha256` 고정 + 적용 뷰 해시), `PATCH-08~10`(MD 문구·부록 명세), `PATCH-INDEX.md`
4. `r2-1-integrated-correction/01-COUNTEREXAMPLES-R2-1.md` — 직접 관련 반례 15건(Astra §14.1 요구 11건 전부 + CE-01c·01d·02c + 보강 CE-15d)
5. `r2-1-integrated-correction/02-INDEPENDENT-STATIC-REVIEW.md` — 생산 로직과 분리된 제2의 읽기(파일·줄·입력→오출력·잔여 위험)
6. `r2-1-integrated-correction/03-DIFF-SUMMARY-C1R2-N01-N06.md` — R2 원본 대비 변경 차이표(JSON 패치 7 적용 뷰 해시·MD 패치 3·신규 계약·지적별 변경)
7. `r2-1-integrated-correction/verify_r2_1_integrated.py` · `evidence/verification-result.json` · `evidence/verification-run.log` — 통합 교차 정합성 검사기와 실행 결과(48/48, 음성 대조 9/9)
8. `r2-1-integrated-correction/evidence/preservation-905-recheck.json` · `r2-originals-baseline.json` · `r2-original-go-cycle-model.json` · `sha256sums-check.txt`

## 2. R2.1 보완 요약 — `C1R2-N01~N06` (6/6) 1:1 매핑

### 2.1 `C1R2-N01~N06` 1:1 요약 (상세는 `00-R2-1-INTEGRATED-CORRECTION.md`·정본 계약)

| ID | 최종 심각도 | 연결 기존 항목 | 결함(원문 요약) | R2.1 보완 설계 | 정본 계약·패치·반례 | 트랙 |
|---|---|---|---|---|---|---|
| C1R2-N02 | **Critical** | C1R1-N03 | `PRODUCT_START_ALLOWED` 논리곱이 `GO_INVARIANTS_VERIFIED`(child spawn·RUNNING·GO_SENT 영속 이후에만 가능)를 원소로 가져 정상 시작이 순환, S09/S10 첫 dispatch 중복 해석 | 사전 시작 자격 `CANDIDATE_PRESTART_ALLOWED`(= `PRODUCT_START_ALLOWED`)·`GO_RELEASE_ALLOWED`·`GO_RECORD_ACCEPTED`(사후) 3분리, `GO_INVARIANTS_VERIFIED`를 `forbidden_atoms`로 제거(R8.1 8불변조건은 삭제·약화 없이 사후로 이동), 단일 상태표·정상 경로 52단계·12 gate 평가·원소 생산 시점 표, S09 후보 1 dispatch 단일 지점(S09는 `PRODUCT_START_ALLOWED` 평가·child fork·GO 없음) + S10 후보 1 Running부터(재평가·재영속 금지, `DISPATCH_ALREADY_PERSISTED`), 후보 2~4 `PRIOR_CANDIDATES_TERMINAL_SUCCESS`·CG-11·CG-12 | `contracts/c1-r2-1-go-release-and-dispatch-contract.json` · `PATCH-04/05/06/10` · `CE-13b/13c/13d` | R2-A |
| C1R2-N01 | **High** | C1R1-N01 | CRR/CRO(`consumption-requests/v1`)·EOL(`execution-ownership/v1`)·원장(`ledger/v1`)이 같은 `iaas-evidence` 저장소·같은 쓰기 자격·같은 관리 경계 → 저장소 전체 회귀에 독립 근거 없음(A1 전후 반례 A·B) | L-A1(유지)·**L-A2**(신설) 분리. HK 통제 저장소 전용 독립 기록 3종: `HK_RSC`(앵커 `evidence_repo_ref_snapshot`, `RSC-V1`), `HSA-P1`(Phase-1 시작 승인, `CRR.request_id` 일치), `HSA-P2`(Phase-2 시작 승인, `SECOND_PHASE2_START_AUTHORIZATION_CONFLICT`) — 모두 기계 쓰기 불가. 파생 상태 DER-01/03 → `COMMON_REPO_LOSS_OR_RESTORE_SUSPECTED` → BLOCKED(자동 재소비·재개 0), DER-06 읽기 실패 → `INDEPENDENT_EVIDENCE_UNAVAILABLE` fail-closed, NR-01~05 미확인 재개 금지, `CONSUMPTION_ELIGIBLE`/`DISPATCH_ELIGIBLE`/CG-11 편입 | `contracts/c1-r2-1-ledger-common-rollback-boundary-contract.json` · `PATCH-03/04/06/10` · `CE-01b/01c/01d/02b/02c` | R2-A |
| C1R2-N03 | **High** | C1R1-N01 | A2 다중 발급(후보별 추가·최종 수락 전 필수·복구 해소)을 허용하면서 `anchor_seq=2` 고정 → 정상 추가 A2가 `ANCHOR_CONFLICT`, S09 직후 선택 A2의 사전조건("후보 영수증") 부재 | `anchor_kind` 4종과 `anchor_seq`(ledger_instance_id별 전역 유일·단조 0부터 간격 없이) 분리, 종류별 고정 순번 없음. `AC-02_R2_1`·`AC-03_R2_1`(같은 seq 다른 payload·다른 kind → 충돌, 같은 payload 재열람)·`AC-08` 정원(A0 1·seq0, A1 1, A2 ≥1 `PRE_FINAL_ACCEPTANCE` 필수, A3 1·마지막)·`AC-09`(A1은 `RECOVERY_RESOLUTION` 외 A2보다 먼저)·`AC-10`. 선택적 고정점 4종(`FIRST_DISPATCH_FIXED`는 S09 dispatch 기록만 요구·후보 영수증 미요구 / `CANDIDATE_PROGRESS` 후보별 ≤1 / `PRE_FINAL_ACCEPTANCE` S12 필수 / `RECOVERY_RESOLUTION`). 정상 시퀀스 `A0(0)→A1(1)→A2(2)→A2(3)→A2(4)→A3(5)`, 복구 시퀀스 `A0(0)→A2 RECOVERY_RESOLUTION(1)→A1(2)→…` | `contracts/c1-r2-1-anchor-seq-and-checkpoint-contract.json` · `PATCH-03/10` · `CE-15b/15c/15d` | R2-A |
| C1R2-N04 | **Medium** | C1R1-N04 관련 | "토큰 1개당 저장소 1개" 표현과 `CRED-HK-READER`(iaas-approvals·iaas-anchors 2저장소 균일 `contents: read`) 정책 불일치 | 정본 문구 "하나의 기계 자격 = 하나의 명시적 저장소 범위 그룹(집합) + 그 집합 전체에 균일하게 적용되는 하나의 권한 집합". 범위 그룹 4종(`WF_REPO_READ_GROUP`{iaas-sim}·`EVIDENCE_RW_GROUP`{iaas-evidence}·`HK_APPROVAL_ANCHOR_READ_GROUP`{iaas-approvals, iaas-anchors}·`NONE`), 균일성 불변식, HK Reader 2저장소 읽기 구조(Phase-1·Phase-2 검증 스텝별 approvals·anchors 읽기, 후보 접근 0·쓰기 0), 금지 표현 활성 0건, R2-B 설계 L125 문구 정정 명세 | `contracts/c1-r2-1-credential-scope-group-contract.json` · `PATCH-07/08` · `GC-02c` | R2-B |
| C1R2-N05 | **High** | C1R1-N04 관련 | `CRED-EVIDENCE-WRITER`·`CRED-HK-READER`는 HK-D7 발급 이후 생성인데 PRE-A #27은 실제 토큰 실효 권한·org/repo 권한·secret 접근·App 설치 권한 **실측 기록**을 요구 → 발급 전·후 검증 경계 공백 | 수명주기 4단계: **L1 `PRE-A-27`**(발급 전, `requires_actual_issued_credential=false`, 증거 E27-01~05: 조직·저장소 권한 인벤토리·workflow permissions 선언 대조·발급 통제·발급 주체 분리·자격별 허용 범위 정책 대조·후보 자격 격리 구조, 실발급 토큰 실효 권한·비밀값·JWT 제외), **L2 `S04-G1`**(신규, HK-D7·발급 이후·S04 이전, `requires_actual_issued_credential=true`, ES04-01~05: 실제 선택 저장소 범위·부여 권한 집합·수명주기·대상별 읽기 접근 결과·발급 주체/실행 주체 분리·후보 분리), **L3**(S08 RV-19·RV-20 + 매 후보 GO CG-12), **L4**(DG-6 종료 후 회수·만료·잔존 확인, 누락 시 `FINAL_ACCEPTANCE_UNCONFIRMED`). 순서 모순 차단 규칙, `CONSUMPTION_ELIGIBLE`에 `POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED`, #27 상태 `NOT_RUN` 유지 | `contracts/c1-r2-1-credential-lifecycle-and-pre-a-27-contract.json` · `PATCH-04/06/07/09` · `GC-02b` | R2-B |
| C1R2-N06 | **High** | C1R1-N07 | R2-A는 S06 소비·S07 A1 이후 S08 VM-2 재검증으로 바꿨으나 R2-C `01-PRE-A-28-CHECKLIST-R2.json`의 `c1_execution_environment_revalidation`(L1272-1294)은 "실제 실행 VM 생성 → [이 계층] → PRE-B → 원장 승인 소비 → DURABLE GO", `on_mismatch` "원장 소비 전 차단(exit 78)"을 유지(`S08` 0건), 입력 manifest 445건 전부 `measurement_phase="PRE-A + EXECUTION_PRE_CONSUME + POST"` | `PATCH-01`: `c1_execution_environment_revalidation` 교체(`position` "S06 승인 소비 → S07 HK A1 → S08 VM-2 실제 환경 재검증(RV-30) → DISPATCH_ELIGIBLE → S09/S10", `revalidation_stage=S08`, `pre_consumption_revalidation_required=false`, `vm1_product_input_access_required=false`, S08 불일치 시 소비 보존·재사용 금지·자동 재시도 0·`product_started=false`·`execution=BLOCKED`, `semantic_invariants` 6종 추가·기존 N09 4종 유지). `PATCH-02`: manifest 445/445 → **`PRE-A + S08_EXECUTION_VM_REVALIDATION + POST`**(다른 필드 변경 0, 최상위 `measurement_phase_contract_r2_1` 추가, 구형 값 거부). `PATCH-09`: PRE-A MD §5 부록. 활성 계약·적용 뷰 구형 0건, 원본 구형 검출(음성 대조) | `contracts/c1-r2-1-s08-timing-unification-contract.json` · `c1-r2-1-measurement-phase-mapping-contract.json` · `PATCH-01/02/09` · `EC-12b/12c` | R2-C |

> Round 3 회신 첫머리·§1의 신규 지적 집계 `Critical 1 / High 3 / Medium 2`는 오기이며, **§18.1·§24·§26 최종 JSON 기준 `Critical 1 / High 4 / Medium 1`**이 최종 유효 집계입니다(`count_erratum`). 이 문서와 R2.1 계약·매니페스트는 최종 유효 집계를 씁니다.

### 2.2 추가 자료 요청 `R2.1-MR-01~04` 대응 (Astra Round 3 §21)

| 요청 ID | 요청 자료 | R2.1 산출물 | 상태 |
|---|---|---|---|
| R2.1-MR-01 | 단일 정상 실행 시퀀스 및 GO 단계별 진리표 (N02 종결) | `contracts/c1-r2-1-go-release-and-dispatch-contract.json`(단일 상태표·3판정·원소 생산 시점·정상 경로 52단계·12 gate 평가·`gate_evaluations_normal_path`·S09/S10 dispatch 유일성·후보 2~4) · `evidence/verification-result.json` `truth_table` 12행 · `PATCH-04/05/06` · `CE-13b/13c/13d` · `02-INDEPENDENT-STATIC-REVIEW.md` | 포함 |
| R2.1-MR-02 | 최신성·소유권·앵커 순번 정정 계약과 추가 반례 (N01·N03 종결) | `contracts/c1-r2-1-ledger-common-rollback-boundary-contract.json` · `c1-r2-1-anchor-seq-and-checkpoint-contract.json` · `PATCH-03` · `01-COUNTEREXAMPLES-R2-1.md`(CE-01b/c/d·CE-02b/c·CE-15b/c/d) · `evidence/r2-original-go-cycle-model.json` | 포함 |
| R2.1-MR-03 | 자격별 권한 및 PRE-A #27 전후 생명주기 매트릭스 (N04·N05 종결) | `contracts/c1-r2-1-credential-scope-group-contract.json` · `c1-r2-1-credential-lifecycle-and-pre-a-27-contract.json` · `PATCH-07` · `PATCH-08` · `GC-02b/02c` | 포함 |
| R2.1-MR-04 | 현행 PRE-A JSON·입력 측정 시점 정정 및 트랙 간 정합성 결과 (N06 종결) | `contracts/c1-r2-1-s08-timing-unification-contract.json` · `c1-r2-1-measurement-phase-mapping-contract.json` · `PATCH-01` · `PATCH-02` · `PATCH-09` · `PATCH-10` · `03-DIFF-SUMMARY-C1R2-N01-N06.md` · `verify_r2_1_integrated.py` · `evidence/verification-result.json` · `evidence/verification-run.log` · `SHA256SUMS.txt` | 포함 |

## 3. R2.1 검증 결과 요약 (작성자 로컬 읽기 전용, 외부 변경 0회)

- **원본 체크섬**: `r2-1-integrated-correction/` **31파일 / 397,297 B** 전부 원본 바이트와 동일. 원본 `SHA256SUMS.txt` 자기 제외 **29/29 OK**(R2-B 체크섬 제외 규칙: 전체 31파일 − `SHA256SUMS.txt` − 검증 후 생성되는 `evidence/sha256sums-check.txt`); 상위 `SHA256SUMS.txt` **33항목**(제어 2 + 원본 31) 자기 제외, `sha256sum -c` **33/33 OK**.
- **통합 교차 정합성 검사기 `verify_r2_1_integrated.py`**: **총 48검사 — 48 PASS / 0 FAIL, 양성 39 · 음성 대조 9/9 검출, gate = PASS** (`evidence/verification-result.json`, 로그 `evidence/verification-run.log`). 그룹별: `A_INPUT_INTEGRITY` 7(R2 원본 78파일 재해시 무변경·R2 자체 SHA256SUMS 3종 23/23·20/20·31/31·905 보존 0/0/0·경계 플래그·민감정보 `PASS_0_HITS`·색인·패치 적용 뷰) · `B_N02_GO_RELEASE` 10(음성 2: 순환 0/원본 순환 검출·12 gate 평가 × 원소 생산 ordinal < 평가 ordinal 위반 0·dispatch 후보별 1회·후보 1=S09·중복 모델 검출) · `C_N01_ROLLBACK_BOUNDARY` 6(음성 1) · `D_N03_ANCHOR_SEQ` 4(음성 2) · `E_N04_SCOPE_GROUP` 6(음성 1) · `F_N05_CREDENTIAL_LIFECYCLE` 6(음성 1) · `G_N06_S08_UNIFICATION` 9(음성 2: R2 원본 구형 객체·445건 검출, 패치 적용 뷰 구형 0).
- **진리표 `truth_table` 12행**(4후보 × 3 gate: `CANDIDATE_PRESTART_ALLOWED` 원소 10 · `GO_RELEASE_ALLOWED` 8 · `GO_RECORD_ACCEPTED` 4) 전건 `ok=true`(최대 생산 ordinal < 평가 ordinal: 1번 후보 5/6, 8/9, 13/14 … 4번 후보 41/42, 44/45, 49/50).
- **패치 적용 뷰 해시 일치(A-07, 매 실행 재계산 대조)**: `PATCH-01` `379e1bd9ad70f152…` 84,984 B · `PATCH-02` `e339ebc3d0cb7a7d…` 544,643 B · `PATCH-03` `59c05e0a95f264a7…` 19,293 B · `PATCH-04` `9ce4eb1ff45ecb17…` 20,829 B · `PATCH-05` `194b83fba48f7c83…` 20,617 B · `PATCH-06` `ef6017b7fe54e242…` 30,042 B · `PATCH-07` `73a71a8b65672fdf…` 28,022 B.
- **R2 원본 무변경**: 3폴더 78파일 / 3,560,817 B 재해시 78/78 일치, 추가·누락 0(`A-01`; `evidence/r2-originals-baseline.json`).
- **보존 905 기준선**: **905엔트리 / 44,750,230 B · changed 0 · missing 0 · added 0** = `0/0/0`(`A-03`; `evidence/preservation-905-recheck.json`).
- **민감정보 스캔(작성자 로컬)**: `PASS_0_HITS`(`A-05`); 게시 전 스테이징 사전 스캔도 `PASS_0_HITS`(34파일 / 496,230 B).
- **반례**: `01-COUNTEREXAMPLES-R2-1.md` — Astra Round 3 §14.1 요구 하위 사례 11건(CE-01b, CE-02b, CE-13b, CE-13c, CE-13d, CE-15b, CE-15c, EC-12b, EC-12c, GC-02b, GC-02c) 전부 + R2.1 추가 3건(CE-01c, CE-01d, CE-02c) + 보강 CE-15d = 15건, 전건 PASS(정적 계산). R2-A 기존 반례 CE-01~17은 폐기하지 않았습니다.
- **상태 유지**: `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=false`, `PRE_A=NOT_RUN`, `PRE_A_SATISFIED=0`, `HK_D7=NOT_ISSUED`, `EXECUTION=BLOCKED`, 실제 663건 `NOT_RUN`, `actual_billing_microusd=null`, `additional_charge_ceiling_microusd=0`, `C1=PARTIAL`, `C1_CURRENT_STATE=UNCONFIRMED`.
- **미확인·잔여 위험**: ① R2.1은 **설계·계약·정적 검사만** 했습니다 — 구현 0, 외부 접속 0, 자격 발급 0, 조직·저장소 변경 0, PRE-A 실측 0, 제품 663건 0. ② 실제 GitHub raw 원문 재접속이나 78파일 외부 대조는 하지 않았고 로컬 R2 원본 폴더(읽기 전용)를 기준으로 했습니다. ③ R2 원본 파일은 수정하지 않으므로 소비자는 반드시 R2.1(`contracts/`·`patches/` 적용 뷰)을 활성 계약으로 읽어야 합니다. ④ HSA-P1/HSA-P2·HK_RSC 스냅샷은 **HK 수동 절차**이며 누락 시 fail-closed로만 차단합니다(HK 결정 DG-1). HSA-P1이 있고 job이 시작 전 취소된 정상 경우도 보수적으로 차단(CE-01d, HK 해소 레코드로만 닫음). ⑤ `iaas-approvals`·`iaas-anchors`·HK 계정까지 함께 침해하는 조직 전체 재작성은 범위 밖입니다. ⑥ `previous_checkpoint_ref`·앵커 실값, `GO_RELEASE_ALLOWED`·`GO_RECORD_ACCEPTED`의 구현 코드 연결(`_verify_persistent_go_record()`)은 구현 단계(BUILD-OFFLINE) 확인 대상입니다.

## 4. 이 게시물의 경계·투명 고지

- **게시**: HK 승인 **#180908**(2026-12-31 18:03:37 KST 카드 답변 ① "R2.1 단일 통합 정정 착수 (C1R2-N01~N06 + 반례만, 완료 시 Pilot-023 자동 게시)")에 따라 `rhk103/DART-`(감사자료 전용 비공개 저장소)에 새 폴더 `iaas-c1-remediation-r2-1-pilot-023/`만 추가하는 **단일 비강제 fast-forward 커밋**. 부모 커밋(git parent) = `c90dbcafc27fb422e255cb0178a4c62b76d1ba03`(`Pilot-022`), `parent_iaas_commit`도 같은 커밋입니다. 기존 폴더 수정·삭제 0, 강제 푸시 0, `D-03` 미혼합, `rhk103/dart` 무접촉.
- **구성**: 제어 3파일(`00-CASE-MANIFEST.json`, `01-REVIEW-REQUEST.md`, `SHA256SUMS.txt`) + 원본 31파일(`r2-1-integrated-correction/`) = **34파일 / 496,230 B**. 아카이브(zip 등) 없음.
- **R2 원본 78파일 미재게시**: `r2_78_files_republished: false`. R2 원본 78파일(3,560,817 B)은 부모 커밋 `c90dbcaf…`의 `iaas-c1-remediation-r2-pilot-022/`를 그대로 참조하며, 이 게시물에는 들어 있지 않습니다. R2.1 패치는 원본 사본(메모리)에만 적용한 **적용 뷰**와 델타 명세이며 R2 원본 파일은 어떤 패치에도 수정되지 않습니다(재해시 78/78 일치).

**투명 고지 (HK 결정·제안값·변경점 — 검토 시 판단 근거로 봐 주세요)**

1. **DG-1 대기**: Round 3 판정에서 DG-1(설계 확정)은 `CONDITIONAL`이며, **방안 A**(소비 후 S08 재검증·소비 소진 위험 수용), **N01의 HSA-P1/HSA-P2 절차·HK_RSC 필드 추가 채택**, **N05의 `S04-G1` 신규 게이트·#27 해석 분리(HK-D6)**, `/workspace/c1/` 제어 루트, ALL_445, 읽기·쓰기 자격 분리, 신규 저장소 2개는 모두 **HK 결정 대상**입니다. R2.1은 이들을 채택·승인으로 선언하지 않으며, 정정본 제출 후 **결정 대기** 상태입니다.
2. **제안값 `/workspace/c1/`**: 신규 C1 코드 루트 **`/workspace/c1/`**은 Round 3에서도 **미승인 제안값**입니다(HK-D2 경로 레이아웃 승인 대상). `ownership_epoch` 초기 1, 후보 잔여 창 360초도 제안값 그대로입니다.
3. **`execution_plan_sha256 = null` / `EXECUTION_PLAN_SHA256_STATUS=NOT_COMPUTED`**: `execution_plan_id`·`execution_id`는 HK-D7 발급 시 HK가 부여하므로 R2.1에서도 임의 값·digest를 만들지 않았습니다. `candidate_roster_sha256`(제출값 `509d10bb…4c56`)도 독립 재산출하지 않았습니다.
4. **HSA 기록의 HK 부담**: 소비 시도 1회당 HSA-P1 1건, Phase-2 시작 승인 1건(HSA-P2), 앵커 1건당 RSC 스냅샷 — 모두 HK 기존 수동 commit 흐름에 붙습니다. HSA-P1이 있는데 job이 시작되지 않은 정상 취소도 보수적으로 차단되며 HK 해소 레코드로 닫습니다.
5. **검증 성격**: R2.1은 설계·계약·정적 검사만 했습니다. 구현 0, 외부 접속 0, 자격 발급 0, 조직·저장소 변경 0, PRE-A 실측 0, 제품 663건 0. 실제 GitHub raw 원문 재접속이나 78파일 외부 대조는 하지 않았고 로컬 R2 원본 폴더(읽기 전용)를 기준으로 했습니다.
6. **R2-B 체크섬 제외 규칙(Astra §15.6)**: R2.1 `SHA256SUMS.txt` 제외 규칙은 `전체 파일 수 − SHA256SUMS.txt − 체크섬 검증 후 생성되는 evidence/sha256sums-check.txt` = 31 − 1 − 1 = **29항목**입니다.
7. **원본 경로 문자열**: 원본 문서 안의 샌드박스 경로 문자열(`/workspace/...`)은 기존 Pilot-001~022와 동일하게 원본 그대로 게시·고지합니다. 개인정보·시크릿·VM IP·전화·이메일은 0건(`PASS_0_HITS`)입니다.
8. **공개 저장소**: 인터넷 누구나 볼 수 있고 Git 이력은 영구 보존됩니다. **최종 승인권자**: HK 단독. 이 패키지는 승인 기록·환경 지정서·실행 권한이 아니며 어떤 권한도 부여하지 않습니다(`approval_issued=false`).

## 회신 형식 (요청) — 맨 마지막 요약 JSON 블록

**상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `round: 4`, `approval_issued: false`)를 붙여 달라.**

구체적으로:

1. **본문 = 상세 기술 검토 보고서**: 회신 첫머리부터 사람이 읽는 상세 보고서를 작성해 주세요. ① 전체 판정과 근거, ② `C1R2-N01~C1R2-N06` 6건별 R2.1 보완 검토 결과와 근거(문서·행·수치·해시 핀), ③ `R2.1-MR-01~R2.1-MR-04` 각 자료의 확인 결과, ④ `DG-1~DG-6` 결정 게이트 R2.1 재검토(특히 DG-1 대기·제안값·`execution_plan_sha256=null`), ⑤ 트랙 간 정합성(R2-A↔R2-B↔R2-C)과 R2 부모 커밋 원본 대비 패치 적용 뷰 정합성, 신규 결함·잔여 위험·경계 표기 검토, ⑥ 권고 조치(`recommended_disposition`)를 **생략·요약 없이 전부** 적어 주세요.
2. **맨 마지막 = 기계 검증용 요약 JSON 블록 하나**: 상세 보고서 본문이 끝난 뒤, 문서의 **맨 마지막**에 ```` ```json ... ``` ```` 코드 블록 **하나**를 두고 그 안에 아래 형식의 JSON 객체 **하나**를 넣어 주세요.

요약 JSON 필수 필드(`IAAS-ASTRA-REPLY-V1`):

- `transport_version`: `"IAAS-ASTRA-REPLY-V1"`
- `case_id`: `"IAAS-C1-REMEDIATION-DESIGN-PILOT-023"`
- `in_reply_to`: `"IAAS-C1-REMEDIATION-DESIGN-01"` (동일 스레드 원 작업 단위)
- `reply_to_message_id`: `"MSG-6864f72d85b56426d934a9a4056040e8"` (`00-CASE-MANIFEST.json`의 `message_id` 값)
- `round`: `4`
- `auditor`: `"ASTRA"`
- `manifest_sha256`: `00-CASE-MANIFEST.json` **파일 바이트 그대로**의 SHA-256 (64자리 소문자 hex)
- `verdict`: `"PASS"`(R2.1이 요구를 충족하고 중대한 결함 없음) / `"CONDITIONAL"`(조건·수정 권고 있음) / `"FAIL"`(중대 결함·구조 오류로 추가 수정 필요) / `"BLOCK"`(파일을 읽지 못함)
- `rationale`: 전체 판정 이유 1문장 이상
- `finding_disposition_review`: 객체 하나에 `C1R2-N01`~`C1R2-N06` **6개 키**. 각 값: `{"disposition": "CLOSED|PARTIAL|OPEN|NOT_VERIFIED", "summary": "판정 요약", "evidence_ref": "확인한 파일·행·수치"}`
- `r2_1_mr_review`: 객체 하나에 `R2.1-MR-01`~`R2.1-MR-04` **4개 키**. 각 값: `{"disposition": "ACCEPTED|PARTIAL|MISSING", "summary": "...", "evidence_ref": "..."}`
- `decision_gate_review`: 객체 하나에 `DG-1`~`DG-6` **6개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}`
- `focus_reviews`: 객체 하나에 아래 **10개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}` — 키: `c1r2_n01_ledger_common_rollback_boundary_review`, `c1r2_n02_go_release_and_dispatch_review`, `c1r2_n03_anchor_seq_and_checkpoint_review`, `c1r2_n04_credential_scope_group_review`, `c1r2_n05_credential_lifecycle_and_pre_a_27_review`, `c1r2_n06_s08_timing_unification_review`, `cross_track_active_contract_consistency_review`, `r2_originals_non_republished_parent_reference_review`, `preservation_905_and_boundary_review`, `internal_consistency_and_hash_pin_review`
- `artifacts_verified`: 읽고 확인한 파일의 `{"artifact_id", "sha256"}` 목록 — 값은 `00-CASE-MANIFEST.json`의 `files[]` 사용(예: `REQUEST` = 이 문서, `r2-1-integrated-correction/00-R2-1-INTEGRATED-CORRECTION.md`, `r2-1-integrated-correction/contracts/c1-r2-1-go-release-and-dispatch-contract.json` 등). 최소한 `REQUEST`와 통합 정정 정본을 포함해 주세요.
- `findings`: 신규로 발견한 사항 배열(없으면 `[]`). 각 원소: `{"id", "severity": "Critical|High|Medium|Low|Info", "summary", "evidence_ref"(선택), "status": "OPEN|CLOSED|PARTIAL|NOT_VERIFIED"}`
- `additional_material_requests`: 추가 자료 요청 배열(없으면 `[]`). 각 원소: `{"request_id", "paths", "reason"}`
- `approval_issued`: **항상 `false`** — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `issued_at_utc`: 회신 시각 UTC (예: `2026-12-31T10:00:00Z`)
- (권장, 선택) `recommended_disposition`, `verification_scope`, `handover`

요약 JSON 골격(값은 직접 확인해서 채웁니다):

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-C1-REMEDIATION-DESIGN-PILOT-023",
  "in_reply_to": "IAAS-C1-REMEDIATION-DESIGN-01",
  "reply_to_message_id": "MSG-6864f72d85b56426d934a9a4056040e8",
  "round": 4,
  "auditor": "ASTRA",
  "manifest_sha256": "<00-CASE-MANIFEST.json 바이트의 SHA-256>",
  "verdict": "CONDITIONAL",
  "rationale": "...",
  "finding_disposition_review": {
    "C1R2-N01": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R2-N02": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R2-N03": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R2-N04": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R2-N05": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R2-N06": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."}
  },
  "r2_1_mr_review": {
    "R2.1-MR-01": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "R2.1-MR-02": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "R2.1-MR-03": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "R2.1-MR-04": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."}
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
    "c1r2_n01_ledger_common_rollback_boundary_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "c1r2_n02_go_release_and_dispatch_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "c1r2_n03_anchor_seq_and_checkpoint_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "c1r2_n04_credential_scope_group_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "c1r2_n05_credential_lifecycle_and_pre_a_27_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "c1r2_n06_s08_timing_unification_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "cross_track_active_contract_consistency_review": {"verdict": "CONDITIONAL", "summary": "...", "evidence_ref": "..."},
    "r2_originals_non_republished_parent_reference_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "preservation_905_and_boundary_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "internal_consistency_and_hash_pin_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  },
  "artifacts_verified": [
    {"artifact_id": "REQUEST", "sha256": "<01-REVIEW-REQUEST.md의 sha256>"},
    {"artifact_id": "r2-1-integrated-correction/00-R2-1-INTEGRATED-CORRECTION.md", "sha256": "<해당 파일 sha256>"},
    {"artifact_id": "r2-1-integrated-correction/contracts/c1-r2-1-go-release-and-dispatch-contract.json", "sha256": "<해당 파일 sha256>"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2026-12-31T10:00:00Z"
}
```
